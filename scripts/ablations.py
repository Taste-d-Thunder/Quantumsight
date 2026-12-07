"""Systematic ablation study suite for QuantumSight hybrid & classical models.

Evaluates three ablation axes against the parameter-matched/CNN baseline:
  1. qubits   : sweep quantum register width (e.g., 2, 3, 4 qubits)
  2. depth    : sweep variational circuit depth (e.g., 1, 2, 3, 4 layers)
  3. encoding : compare 'amplitude' vs 'angle' quantum feature encodings

Outputs per-run metrics, aggregated mean +- std summaries, checkpoints, and
comparison plots under results/ablations/<dataset>/.

Usage:
    python scripts/ablations.py --dataset MNIST --ablation all --epochs 10 --seeds 42 0 1
    python scripts/ablations.py --dataset STL10 --ablation qubits --qubits 2 3 4 --epochs 20
"""
import os
import gc
import sys
import copy
import time
import random
import argparse

if os.name == 'nt':
    _dll_dirs = [
        os.path.join(sys.prefix, 'bin'),
        os.path.join(sys.prefix, 'Library', 'bin'),
        os.path.join(sys.prefix, 'Lib', 'site-packages', 'torch', 'lib'),
    ]
    _extra_paths = [d for d in _dll_dirs if os.path.isdir(d)]
    if _extra_paths:
        os.environ['PATH'] = os.pathsep.join(_extra_paths) + os.pathsep + os.environ.get('PATH', '')
        for _d in _extra_paths:
            if hasattr(os, 'add_dll_directory'):
                os.add_dll_directory(_d)
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import OneCycleLR, CosineAnnealingWarmRestarts
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs.config import DEVICE, DATASETS
from src.data.data_loader import get_data_loaders
from src.models.hybrid_model import EnhancedHybridModel
from src.models.classical_model import EnhancedClassicalCNN
from src.training.metrics import compute_metrics
from src.utils.adversarial import evaluate_adversarial_robustness
from src.utils.resource_tracker import ResourceTracker

CRITERION = nn.CrossEntropyLoss(label_smoothing=0.1)


def set_seed(seed: int) -> None:
    """Fix RNG state across Python, NumPy, and PyTorch for reproducible splits and init."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def build_model_and_optim(
    model_kind: str,
    dataset_name: str,
    num_qubits: int,
    num_layers: int,
    encoding: str,
    epochs: int,
    steps_per_epoch: int,
    lr_hybrid: float = 0.001,
    max_lr_hybrid: float = 0.002,
    lr_classical: float = 0.003,
):
    """Instantiate model, optimizer, and LR scheduler matching scripts/train.py."""
    if model_kind == 'hybrid':
        model = EnhancedHybridModel(
            dataset_name,
            num_qubits=num_qubits,
            num_layers=num_layers,
            encoding=encoding,
        ).to(DEVICE)
        optimizer = optim.AdamW(model.parameters(), lr=lr_hybrid, weight_decay=0.01)
        scheduler = OneCycleLR(
            optimizer,
            max_lr=max_lr_hybrid,
            steps_per_epoch=max(steps_per_epoch, 1),
            epochs=epochs,
            pct_start=0.3,
        )
    else:
        model = EnhancedClassicalCNN(dataset_name).to(DEVICE)
        optimizer = optim.Adam(model.parameters(), lr=lr_classical, weight_decay=0.005)
        scheduler = CosineAnnealingWarmRestarts(optimizer, T_0=5, T_mult=1, eta_min=1e-5)

    return model, optimizer, scheduler


def train_one_epoch(model, train_loader, optimizer, scheduler, is_hybrid: bool, tracker: ResourceTracker, max_batches=None):
    """Run one training epoch and return (avg_loss, resource_dict)."""
    model.train()
    running_loss = 0.0
    batches = 0
    tracker.start()

    for batch_idx, (data, target) in enumerate(train_loader):
        if max_batches is not None and batch_idx >= max_batches:
            break
        data, target = data.to(DEVICE), target.to(DEVICE)
        optimizer.zero_grad()
        loss = CRITERION(model(data), target)
        loss.backward()
        if is_hybrid:
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if scheduler is not None:
            scheduler.step()
        running_loss += loss.item()
        batches += 1

    resources = tracker.end()
    avg_loss = running_loss / max(batches, 1)
    return avg_loss, resources


def evaluate_split(model, loader, metric_epoch: int = 10, max_batches=None):
    """Evaluate model on a DataLoader and return loss, accuracy, precision, recall, and macro F1."""
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    all_preds, all_targets = [], []

    with torch.no_grad():
        for batch_idx, (data, target) in enumerate(loader):
            if max_batches is not None and batch_idx >= max_batches:
                break
            data, target = data.to(DEVICE), target.to(DEVICE)
            out = model(data)
            total_loss += CRITERION(out, target).item()
            preds = out.argmax(dim=1)
            correct += preds.eq(target).sum().item()
            total += target.size(0)
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(target.cpu().numpy())

    avg_loss = total_loss / max(total, 1)
    acc = 100.0 * correct / max(total, 1)
    precision, recall, f1 = compute_metrics(all_targets, all_preds, metric_epoch)
    return avg_loss, acc, precision, recall, f1


def run_single_config(
    spec: dict,
    dataset_name: str,
    train_loader,
    val_loader,
    test_loader,
    epochs: int,
    ckpt_dir: str,
    eval_robustness: bool = True,
    max_batches=None,
) -> dict:
    """Train one ablation configuration, evaluate best checkpoint on test split, and return metrics."""
    set_seed(spec['seed'])
    is_hybrid = spec['model'] == 'hybrid'
    steps = min(len(train_loader), max_batches) if max_batches is not None else len(train_loader)

    model, optimizer, scheduler = build_model_and_optim(
        model_kind=spec['model'],
        dataset_name=dataset_name,
        num_qubits=spec['num_qubits'],
        num_layers=spec['num_layers'],
        encoding=spec['encoding'],
        epochs=epochs,
        steps_per_epoch=steps,
    )

    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    tracker = ResourceTracker()
    best_val_acc = -1.0
    best_state = None
    epoch_times, peak_mem_gb = [], 0.0

    tag = (
        f"{spec['ablation_type']} | {spec['model']} | enc={spec['encoding']} | "
        f"q={spec['num_qubits']} | L={spec['num_layers']} | seed={spec['seed']}"
    )
    print(f"\n{'=' * 72}\nRUN: {tag} (trainable params: {n_params})\n{'=' * 72}")

    t_start = time.time()
    for epoch in range(1, epochs + 1):
        tr_loss, res = train_one_epoch(
            model, train_loader, optimizer, scheduler, is_hybrid, tracker, max_batches=max_batches
        )
        val_loss, val_acc, _, _, val_f1 = evaluate_split(
            model, val_loader, metric_epoch=max(epoch, 6), max_batches=max_batches
        )
        epoch_times.append(res['time_sec'])
        peak_mem_gb = max(peak_mem_gb, res['memory_gb'])

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state = copy.deepcopy(model.state_dict())

        print(
            f"  Epoch [{epoch:02d}/{epochs:02d}] "
            f"TrainLoss={tr_loss:.4f} ValLoss={val_loss:.4f} "
            f"ValAcc={val_acc:.2f}% ValF1={val_f1:.4f} ({res['time_sec']:.2f}s)",
            flush=True,
        )

    total_train_sec = time.time() - t_start

    if best_state is not None:
        model.load_state_dict(best_state)
        ckpt_name = (
            f"{spec['ablation_type']}_{spec['model']}_{spec['encoding']}_"
            f"q{spec['num_qubits']}_l{spec['num_layers']}_s{spec['seed']}.pth"
        )
        torch.save(best_state, os.path.join(ckpt_dir, ckpt_name))

    test_loss, test_acc, test_p, test_r, test_f1 = evaluate_split(
        model, test_loader, metric_epoch=10, max_batches=max_batches
    )

    pgd_rob = np.nan
    if eval_robustness and max_batches is None:
        pgd_rob = evaluate_adversarial_robustness(model, test_loader, DEVICE, epsilon=0.1)

    print(
        f"  -> Test: Acc={test_acc:.2f}% | P={test_p:.4f} | R={test_r:.4f} | "
        f"MacroF1={test_f1:.4f} | PGD={pgd_rob if not np.isnan(pgd_rob) else 'skipped'}"
    )

    del model, optimizer, scheduler, best_state
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    return {
        **spec,
        'dataset': dataset_name,
        'epochs': epochs,
        'params': n_params,
        'best_val_acc': round(best_val_acc, 4),
        'test_loss': round(test_loss, 6),
        'test_acc': round(test_acc, 4),
        'test_precision': round(test_p, 4),
        'test_recall': round(test_r, 4),
        'test_f1': round(test_f1, 4),
        'pgd_robustness': round(float(pgd_rob), 4) if not np.isnan(pgd_rob) else np.nan,
        'avg_epoch_sec': round(float(np.mean(epoch_times)), 3),
        'total_train_sec': round(total_train_sec, 2),
        'peak_mem_gb': round(peak_mem_gb, 3),
    }


def build_ablation_specs(args) -> list[dict]:
    """Generate ordered ablation configurations across requested axes and seeds."""
    axes = ['qubits', 'depth', 'encoding'] if args.ablation == 'all' else [args.ablation]
    specs = []

    for seed in args.seeds:
        if args.include_classical:
            specs.append({
                'ablation_type': 'baseline',
                'model': 'classical',
                'encoding': 'none',
                'num_qubits': 0,
                'num_layers': 0,
                'seed': seed,
            })

        if 'qubits' in axes:
            for q in args.qubits:
                specs.append({
                    'ablation_type': 'qubits',
                    'model': 'hybrid',
                    'encoding': args.default_encoding,
                    'num_qubits': q,
                    'num_layers': args.default_layers,
                    'seed': seed,
                })

        if 'depth' in axes:
            for l in args.layers:
                specs.append({
                    'ablation_type': 'depth',
                    'model': 'hybrid',
                    'encoding': args.default_encoding,
                    'num_qubits': args.default_qubits,
                    'num_layers': l,
                    'seed': seed,
                })

        if 'encoding' in axes:
            for enc in ('amplitude', 'angle'):
                specs.append({
                    'ablation_type': 'encoding',
                    'model': 'hybrid',
                    'encoding': enc,
                    'num_qubits': args.default_qubits,
                    'num_layers': args.default_layers,
                    'seed': seed,
                })

    return specs


def save_summary_csv(df: pd.DataFrame, out_dir: str) -> pd.DataFrame:
    """Aggregate multi-seed ablation metrics (mean and std) and write ablation_summary.csv."""
    group_cols = ['ablation_type', 'dataset', 'model', 'encoding', 'num_qubits', 'num_layers', 'params']
    metric_cols = ['best_val_acc', 'test_acc', 'test_f1', 'pgd_robustness', 'avg_epoch_sec']
    summary = df.groupby(group_cols, dropna=False)[metric_cols].agg(['mean', 'std']).reset_index()
    summary.columns = [
        f"{col[0]}_{col[1]}" if col[1] else col[0]
        for col in summary.columns.to_flat_index()
    ]
    summary_path = os.path.join(out_dir, 'ablation_summary.csv')
    summary.to_csv(summary_path, index=False)
    return summary


def _plot_sweep(sub_df: pd.DataFrame, x_col: str, x_label: str, title: str, classical_acc, out_path: str, fmt: str):
    """Plot accuracy and epoch duration with mean +- std error bars for a 1D hyperparameter sweep."""
    agg = sub_df.groupby(x_col).agg(
        acc_mean=('test_acc', 'mean'),
        acc_std=('test_acc', 'std'),
        time_mean=('avg_epoch_sec', 'mean'),
        time_std=('avg_epoch_sec', 'std'),
    ).reset_index().sort_values(x_col)
    agg = agg.fillna(0.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))

    ax1.errorbar(
        agg[x_col], agg['acc_mean'], yerr=agg['acc_std'],
        marker='o', linewidth=2, capsize=4, label='Hybrid VQC'
    )
    if classical_acc is not None:
        ax1.axhline(classical_acc, linestyle='--', color='tab:orange', linewidth=1.8,
                    label=f'Classical CNN ({classical_acc:.2f}%)')
    ax1.set_title(f'{title} — Test Accuracy')
    ax1.set_xlabel(x_label)
    ax1.set_ylabel('Test Accuracy (%)')
    ax1.set_xticks(agg[x_col])
    ax1.grid(True, alpha=0.35)
    ax1.legend()

    ax2.errorbar(
        agg[x_col], agg['time_mean'], yerr=agg['time_std'],
        marker='s', color='tab:purple', linewidth=2, capsize=4, label='Hybrid Epoch Time'
    )
    ax2.set_title(f'{title} — Training Time / Epoch')
    ax2.set_xlabel(x_label)
    ax2.set_ylabel('Avg Seconds / Epoch')
    ax2.set_xticks(agg[x_col])
    ax2.grid(True, alpha=0.35)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(out_path, format=fmt, dpi=300, bbox_inches='tight')
    plt.close(fig)


def plot_ablation_results(df: pd.DataFrame, out_dir: str, fmt: str) -> None:
    """Generate plots for each completed ablation axis."""
    base_df = df[df['ablation_type'] == 'baseline']
    classical_acc = float(base_df['test_acc'].mean()) if not base_df.empty else None

    q_df = df[df['ablation_type'] == 'qubits']
    if not q_df.empty:
        _plot_sweep(
            q_df, 'num_qubits', 'Number of Qubits',
            f"{df['dataset'].iloc[0]} Qubit Sweep", classical_acc,
            os.path.join(out_dir, f'ablation_qubits.{fmt}'), fmt
        )

    d_df = df[df['ablation_type'] == 'depth']
    if not d_df.empty:
        _plot_sweep(
            d_df, 'num_layers', 'Circuit Depth (Layers)',
            f"{df['dataset'].iloc[0]} Depth Sweep", classical_acc,
            os.path.join(out_dir, f'ablation_depth.{fmt}'), fmt
        )

    e_df = df[df['ablation_type'] == 'encoding']
    if not e_df.empty:
        combined = pd.concat([e_df, base_df], ignore_index=True)
        combined['label'] = combined.apply(
            lambda r: 'Classical CNN' if r['model'] == 'classical' else f"Hybrid ({r['encoding']})",
            axis=1,
        )
        agg = combined.groupby('label').agg(
            acc_mean=('test_acc', 'mean'),
            acc_std=('test_acc', 'std'),
            f1_mean=('test_f1', 'mean'),
        ).fillna(0.0).reset_index()

        fig, ax = plt.subplots(figsize=(8, 5))
        x = np.arange(len(agg))
        bars = ax.bar(x, agg['acc_mean'], yerr=agg['acc_std'], capsize=5, width=0.5, color=['#00b4d8', '#7209b7', '#f77f00'][:len(agg)])
        top_y = float((agg['acc_mean'] + agg['acc_std']).max())
        pad = max(top_y * 0.025, 0.8)
        for bar, err_val, f1_val in zip(bars, agg['acc_std'], agg['f1_mean']):
            ax.text(
                bar.get_x() + bar.get_width() / 2, bar.get_height() + float(err_val) + pad,
                f"{bar.get_height():.2f}%\n(F1 {f1_val:.3f})", ha='center', va='bottom', fontsize=9
            )
        ax.set_xticks(x)
        ax.set_xticklabels(agg['label'])
        ax.set_ylabel('Test Accuracy (%)')
        ax.set_title(f"{df['dataset'].iloc[0]} Encoding & Baseline Comparison")
        ax.set_ylim(0, min(115, max(top_y * 1.24, top_y + 14, 20)))
        ax.grid(True, axis='y', alpha=0.35)
        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, f'ablation_encoding.{fmt}'), format=fmt, dpi=300, bbox_inches='tight')
        plt.close(fig)


def run_ablations(args) -> None:
    """Execute requested ablation studies, persist CSV results, and render comparison plots."""
    os.chdir(ROOT)
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.join(ROOT, 'results', 'ablations', args.dataset.lower())
    ckpt_dir = os.path.join(out_dir, 'checkpoints')
    os.makedirs(ckpt_dir, exist_ok=True)

    csv_path = os.path.join(out_dir, 'ablation_results.csv')
    existing_df = pd.read_csv(csv_path) if (args.resume and os.path.exists(csv_path)) else pd.DataFrame()
    records = existing_df.to_dict('records') if not existing_df.empty else []

    def already_done(spec: dict) -> bool:
        if existing_df.empty:
            return False
        mask = (
            (existing_df['ablation_type'] == spec['ablation_type'])
            & (existing_df['model'] == spec['model'])
            & (existing_df['encoding'] == spec['encoding'])
            & (existing_df['num_qubits'] == spec['num_qubits'])
            & (existing_df['num_layers'] == spec['num_layers'])
            & (existing_df['seed'] == spec['seed'])
        )
        if 'epochs' in existing_df.columns:
            mask = mask & (existing_df['epochs'] == args.epochs)
        return bool(mask.any())

    specs = build_ablation_specs(args)
    print(f"Dataset: {args.dataset} | Device: {DEVICE} | Total planned runs: {len(specs)}")

    # Group by seed and cache identical (model, encoding, qubits, layers, seed, epochs) runs
    loaders_by_seed = {}
    cached_results = {
        (
            r['model'], r['encoding'], int(r['num_qubits']), int(r['num_layers']),
            int(r['seed']), int(r.get('epochs', args.epochs))
        ): r
        for r in records
    }
    for spec in specs:
        if args.resume and already_done(spec):
            print(f"Skipping completed run: {spec}")
            continue

        cache_key = (
            spec['model'], spec['encoding'], spec['num_qubits'],
            spec['num_layers'], spec['seed'], args.epochs
        )
        if cache_key in cached_results:
            reused = dict(cached_results[cache_key])
            reused['ablation_type'] = spec['ablation_type']
            records.append(reused)
            pd.DataFrame(records).to_csv(csv_path, index=False)
            print(f"\nReusing cached result for {spec['ablation_type']}: {cache_key}", flush=True)
            continue

        seed = spec['seed']
        if seed not in loaders_by_seed:
            set_seed(seed)
            loaders_by_seed[seed] = get_data_loaders(args.dataset, args.batch_size, num_workers=args.num_workers)
        train_loader, val_loader, test_loader = loaders_by_seed[seed]

        result = run_single_config(
            spec=spec,
            dataset_name=args.dataset,
            train_loader=train_loader,
            val_loader=val_loader,
            test_loader=test_loader,
            epochs=args.epochs,
            ckpt_dir=ckpt_dir,
            eval_robustness=not args.skip_robustness,
            max_batches=args.max_batches,
        )
        cached_results[cache_key] = result
        records.append(result)
        pd.DataFrame(records).to_csv(csv_path, index=False)

    if not records:
        print("No ablation results recorded.")
        return

    df = pd.DataFrame(records)
    df.to_csv(csv_path, index=False)
    summary = save_summary_csv(df, out_dir)
    plot_ablation_results(df, out_dir, args.fmt)

    print("\n" + "=" * 72)
    print("ABLATION SUMMARY")
    print("=" * 72)
    print(summary.to_string(index=False))
    print(f"\nSaved results to: {out_dir}")


def parse_args():
    parser = argparse.ArgumentParser(description="QuantumSight Ablation Study Runner")
    parser.add_argument('--dataset', default='MNIST', choices=list(DATASETS.keys()))
    parser.add_argument('--ablation', default='all', choices=['all', 'qubits', 'depth', 'encoding'])
    parser.add_argument('--qubits', nargs='+', type=int, default=[2, 3, 4], help="Qubit counts for qubit sweep")
    parser.add_argument('--layers', nargs='+', type=int, default=[1, 2, 3, 4], help="Layer counts for depth sweep")
    parser.add_argument('--default-qubits', type=int, default=4, help="Fixed qubits for depth & encoding ablations")
    parser.add_argument('--default-layers', type=int, default=2, help="Fixed layers for qubit & encoding ablations")
    parser.add_argument('--default-encoding', default='amplitude', choices=['amplitude', 'angle'])
    parser.add_argument('--epochs', type=int, default=10)
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--num-workers', type=int, default=0 if os.name == 'nt' else 2, help="DataLoader workers")
    parser.add_argument('--seeds', nargs='+', type=int, default=[42], help="Random seeds (e.g., --seeds 42 0 1)")
    parser.add_argument('--fmt', default='png', choices=['png', 'eps', 'pdf'])
    parser.add_argument('--no-classical', dest='include_classical', action='store_false', help="Skip Classical baseline")
    parser.add_argument('--skip-robustness', action='store_true', help="Skip PGD adversarial evaluation")
    parser.add_argument('--resume', action='store_true', help="Skip runs already present in ablation_results.csv")
    parser.add_argument('--max-batches', type=int, default=None, help="Cap batches per epoch for quick smoke testing")
    parser.add_argument('--out-dir', default=None, help="Optional custom output directory (defaults to results/ablations/<dataset>)")
    return parser.parse_args()


if __name__ == "__main__":
    run_ablations(parse_args())
