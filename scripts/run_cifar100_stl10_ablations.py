"""Orchestrate full multi-seed ablations for STL-10 and CIFAR-100.

Runs `scripts/ablations.py` sequentially across STL10 and CIFAR100 using the
same 3-seed (42, 0, 1), 4-axis sweep (baseline + qubits + depth + encoding)
used for the MNIST ablation study, with automatic `--resume` and live log
mirroring under `results/ablations/`.

Examples:
    python scripts/run_cifar100_stl10_ablations.py
    python scripts/run_cifar100_stl10_ablations.py --epochs 20
    python scripts/run_cifar100_stl10_ablations.py --datasets CIFAR100 --epochs 15
    python scripts/run_cifar100_stl10_ablations.py --dry-run
"""
import argparse
import os
import subprocess
import sys
import time
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ABLATION_SCRIPT = os.path.join(ROOT, 'scripts', 'ablations.py')
DEFAULT_DATASETS = ['STL10', 'CIFAR100']


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run full multi-seed ablations for STL-10 and CIFAR-100."
    )
    parser.add_argument(
        '--datasets',
        nargs='+',
        default=DEFAULT_DATASETS,
        choices=['STL10', 'CIFAR100', 'MNIST'],
        help="Datasets to run in order (default: STL10 CIFAR100)",
    )
    parser.add_argument(
        '--epochs',
        type=int,
        default=10,
        help="Training epochs per configuration (default: 10, matching MNIST)",
    )
    parser.add_argument(
        '--stl10-epochs',
        type=int,
        default=None,
        help="Optional epoch override specifically for STL10",
    )
    parser.add_argument(
        '--cifar100-epochs',
        type=int,
        default=None,
        help="Optional epoch override specifically for CIFAR100",
    )
    parser.add_argument(
        '--seeds',
        nargs='+',
        type=int,
        default=[42, 0, 1],
        help="Random seeds (default: 42 0 1)",
    )
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--fmt', default='png', choices=['png', 'eps', 'pdf'])
    parser.add_argument(
        '--no-resume',
        dest='resume',
        action='store_false',
        help="Start fresh instead of resuming from existing ablation_results.csv",
    )
    parser.add_argument(
        '--skip-robustness',
        action='store_true',
        help="Skip PGD adversarial evaluation for faster runs",
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Print planned commands without executing training",
    )
    parser.add_argument(
        '--max-batches',
        type=int,
        default=None,
        help="Cap batches per epoch for quick smoke testing",
    )
    return parser.parse_args()


def _epochs_for(dataset: str, args) -> int:
    if dataset == 'STL10' and args.stl10_epochs is not None:
        return args.stl10_epochs
    if dataset == 'CIFAR100' and args.cifar100_epochs is not None:
        return args.cifar100_epochs
    return args.epochs


def build_command(dataset: str, args) -> list[str]:
    cmd = [
        sys.executable,
        ABLATION_SCRIPT,
        '--dataset', dataset,
        '--ablation', 'all',
        '--qubits', '2', '3', '4',
        '--layers', '1', '2', '3', '4',
        '--epochs', str(_epochs_for(dataset, args)),
        '--batch-size', str(args.batch_size),
        '--seeds', *[str(s) for s in args.seeds],
        '--fmt', args.fmt,
    ]
    if args.resume:
        cmd.append('--resume')
    if args.skip_robustness:
        cmd.append('--skip-robustness')
    if args.max_batches is not None:
        cmd.extend(['--max-batches', str(args.max_batches)])
    return cmd


def run_and_tee(cmd: list[str], log_file) -> int:
    env = os.environ.copy()
    env['PYTHONUNBUFFERED'] = '1'
    if os.name == 'nt':
        py_prefix = os.path.dirname(cmd[0])
        dll_dirs = [
            os.path.join(py_prefix, 'bin'),
            os.path.join(py_prefix, 'Library', 'bin'),
            os.path.join(py_prefix, 'Lib', 'site-packages', 'torch', 'lib'),
        ]
        extra = [d for d in dll_dirs if os.path.isdir(d)]
        if extra:
            env['PATH'] = os.pathsep.join(extra) + os.pathsep + env.get('PATH', '')
    proc = subprocess.Popen(
        cmd,
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        log_file.write(line)
        log_file.flush()
    return proc.wait()


def main():
    args = parse_args()
    os.makedirs(os.path.join(ROOT, 'results', 'ablations'), exist_ok=True)
    log_path = os.path.join(ROOT, 'results', 'ablations', 'cifar100_stl10_ablation.log')

    commands = [(ds, build_command(ds, args)) for ds in args.datasets]
    if args.dry_run:
        print("DRY RUN — planned ablation commands:")
        for ds, cmd in commands:
            print(f"  [{ds}] {' '.join(cmd)}")
        return

    with open(log_path, 'a', encoding='utf-8') as log_f:
        header = f"\n=== Ablation batch started at {datetime.now().isoformat()} ===\n"
        print(header, end='')
        log_f.write(header)

        for ds, cmd in commands:
            t0 = time.time()
            banner = f"\n>>> Starting {ds} full ablation: {' '.join(cmd)}\n"
            print(banner, end='', flush=True)
            log_f.write(banner)

            rc = run_and_tee(cmd, log_f)
            elapsed_min = (time.time() - t0) / 60.0
            footer = f"\n<<< Finished {ds} (exit={rc}, {elapsed_min:.1f} min)\n"
            print(footer, end='', flush=True)
            log_f.write(footer)
            if rc != 0:
                sys.exit(rc)

    print(f"\nAll requested ablations complete. Full log saved to: {log_path}")


if __name__ == '__main__':
    main()
