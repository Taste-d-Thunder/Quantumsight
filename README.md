# QuantumSight — Hybrid Quantum-Classical Image Classification

A modular, config-driven PyTorch and PennyLane framework for benchmarking hybrid convolutional–variational quantum circuit (CNN–VQC) architectures against classical CNN baselines across image classification tasks, multi-seed ablations, feature-space projections, adversarial perturbations, and system resource telemetry.

---

## Overview

**QuantumSight** evaluates `EnhancedHybridModel` (a classical CNN feature extractor paired with a PennyLane variational quantum circuit) alongside `EnhancedClassicalCNN` across three computer vision benchmarks:

- **MNIST**: 10 handwritten digit classes (`1×28×28`, grayscale)
- **CIFAR-100**: 100 fine-grained object classes (`3×32×32`, RGB)
- **STL-10**: 10 natural image classes (`3×96×96`, RGB)

Evaluation covers:
1. **Classification Metrics**: Test accuracy, precision, recall, and macro F1 across full training runs (`50` epochs) and controlled multi-seed ablations (`10` epochs).
2. **Architectural Ablations**: Multi-seed sweeps (`mean ± std`, seeds `42, 0, 1`) over qubit count (`2, 3, 4`), variational depth (`1, 2, 3, 4` layers), and encoding strategy (`amplitude` vs. `angle`).
3. **Feature-Space Geometry**: PCA explained variance, t-SNE embeddings, RBF-SVM decision regions, LDA class separation, and confusion matrices.
4. **Adversarial Robustness**: Projected Gradient Descent (PGD) evaluation (`ε = 0.1`, `α = 0.01`, `10` steps via `torchattacks`).
5. **Resource Telemetry**: Per-epoch training duration, CPU utilization, and memory usage (`psutil`).

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        QuantumSight Pipeline                           │
│                                                                        │
│   ┌────────────┐     ┌──────────────┐     ┌───────────┐                │
│   │   Input    │     │  Classical   │     │  Feature  │                │
│   │   Image    │────>│  CNN Trunk   │────>│  Reducer  │────┐           │
│   │ (C x H x W)│     │ (Conv + Pool)│     │(Dim Scale)│    │           │
│   └────────────┘     └──────────────┘     └───────────┘    │           │
│                                                            ▼           │
│   ┌────────────┐     ┌──────────────┐     ┌───────────┐  Quantum       │
│   │   Class    │<────│ Classification│<───│ Parameter │  State         │
│   │Prediction  │     │     Head     │     │    VQC    │                │
│   │  (Logits)  │     │ (Linear + BN)│     │(Entangle) │                │
│   └────────────┘     └──────────────┘     └───────────┘                │
└────────────────────────────────────────────────────────────────────────┘
```

- **Classical CNN Trunk**: Dataset-scaled `Conv2d + BatchNorm2d + ReLU + MaxPool2d + AdaptiveAvgPool2d(4×4)` blocks.
- **Feature Reducer**: Projects pooled features to `2^n` (`Linear -> ReLU -> Linear -> Softmax`) for amplitude encoding, or `n` (`Linear -> ReLU -> Linear -> Tanh`) for angle encoding.
- **Variational Quantum Circuit (VQC)**: Encodes features onto PennyLane `default.qubit` wires via `AmplitudeEmbedding` or `AngleEmbedding(rotation='Y')`, applies trainable `BasicEntanglerLayers`, and measures Pauli-Z expectation values (`qml.expval(qml.PauliZ(i))`) through `pennylane.qnn.TorchLayer`.
- **Classification Head**: `Linear(n -> 128) -> BatchNorm1d(128) -> ReLU -> Dropout(0.3) -> Linear(128 -> C)`.

### Training Configuration (`configs/config.py`, `scripts/train.py`, `scripts/ablations.py`)

- **Hybrid (`EnhancedHybridModel`)**: `AdamW` (`lr=0.001`, `weight_decay=0.01`), `OneCycleLR` (`max_lr=0.002`, `pct_start=0.3`), gradient norm clipping (`1.0`).
- **Classical (`EnhancedClassicalCNN`)**: `Adam` (`lr=0.003`, `weight_decay=0.005`), `CosineAnnealingWarmRestarts` (`T_0=5`, `eta_min=1e-5`).
- **Objective**: `CrossEntropyLoss(label_smoothing=0.1)`, batch size `64`, `80/20` train/validation split plus official test split.

---

## Repository Structure

```
Quantumsight/
├── configs/
│   ├── __init__.py
│   └── config.py                         # Dataset and experiment registry
├── src/
│   ├── __init__.py
│   ├── data/
│   │   ├── __init__.py
│   │   └── data_loader.py                # Dataset loading, 80/20 splits, transforms
│   ├── models/
│   │   ├── __init__.py
│   │   ├── classical_model.py            # EnhancedClassicalCNN baseline
│   │   └── hybrid_model.py               # EnhancedHybridModel CNN-VQC architecture
│   ├── quantum/
│   │   ├── __init__.py
│   │   ├── device.py                     # PennyLane default.qubit device factory
│   │   ├── encodings.py                  # Batch-safe amplitude and angle circuits
│   │   └── quantum_circuit.py            # Standalone quantum circuit utilities
│   ├── training/
│   │   ├── __init__.py
│   │   ├── metrics.py                    # Precision, recall, and macro/micro F1
│   │   └── trainer.py                    # Training, validation, and checkpointing
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── adversarial.py                # PGD robustness evaluation (eps=0.1)
│   │   └── resource_tracker.py           # Time, CPU, and memory tracking
│   └── visualization/
│       ├── __init__.py
│       └── visualizer.py                 # Curves, confusion matrices, PCA/t-SNE, circuits
├── scripts/
│   ├── train.py                          # Main benchmark training script
│   ├── evaluate.py                       # Saved checkpoint test-split evaluation
│   ├── ablations.py                      # Multi-seed ablation suite
│   └── run_cifar100_stl10_ablations.py   # Sequential STL-10 + CIFAR-100 ablation runner
├── notebooks/
│   └── demo.ipynb                        # Interactive walkthrough notebook
├── presentation/                         # HTML5 deck and 15-slide PPTX generators
├── results/                              # Experiment checkpoints, plots, and ablation CSVs
└── requirements.txt
```

---

## Setup and Usage

### Environment Setup

```bash
conda create -n research python=3.10 -y
conda activate research
pip install -r requirements.txt
```

### 1. Main Training Experiments

```bash
python scripts/train.py --experiment mnist_4q
python scripts/train.py --experiment cifar100_4q
python scripts/train.py --experiment stl10_4q
python scripts/train.py --experiment mnist_2q_angle
```

Outputs checkpoints and diagnostic plots under `results/<experiment_name>/`.

### 2. Evaluate Saved Checkpoints

```bash
python scripts/evaluate.py --experiment mnist_4q --model hybrid --checkpoint best_hybrid_test_MNIST.pth
python scripts/evaluate.py --experiment cifar100_4q --model hybrid --checkpoint best_hybrid_test_CIFAR100.pth
python scripts/evaluate.py --experiment stl10_4q --model hybrid --checkpoint best_hybrid_test_STL10.pth
```

### 3. Systematic Ablation Studies

Run per dataset or batch across `STL10` and `CIFAR100` (with automatic `--resume` and CUDA DLL path configuration on Windows):

```bash
# Single dataset (3 seeds: 42, 0, 1; 10 epochs)
python scripts/ablations.py --dataset MNIST --ablation all --epochs 10 --seeds 42 0 1 --resume

# Sequential STL-10 and CIFAR-100 full ablations
python scripts/run_cifar100_stl10_ablations.py
```

Writes `ablation_results.csv`, `ablation_summary.csv`, checkpoints, and sweep plots (`ablation_qubits.png`, `ablation_depth.png`, `ablation_encoding.png`) under `results/ablations/<dataset>/`.

---

## Experimental Results

### Main Benchmark Runs

| Experiment | Config | Classical Test Acc | Hybrid Test Acc | Hybrid vs. Classical Delta |
| :--- | :--- | :---: | :---: | :---: |
| `mnist_4q` | 4q Amplitude · 50 ep | 98.26% | **99.55%** | **+1.29%** |
| `mnist_2q_angle` | 2q Angle · 10 ep | **98.50%** | 96.32% | -2.18% |
| `cifar100_4q` | 4q Amplitude · 50 ep | 33.34% | **45.54%** | **+12.20%** |
| `stl10_4q` | 4q Amplitude · 50 ep | 58.95% | **74.44%** | **+15.49%** |

### Multi-Seed Ablation Summary (Seeds `42, 0, 1`, `10` Epochs, Batch Size `64`)

#### MNIST (`results/ablations/mnist/ablation_summary.csv`)

| Axis | Model | Encoding | Qubits | Layers | Params | Test Acc (%) | Macro F1 | PGD Robustness (%) | Avg Epoch (s) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline` | Classical | `none` | 0 | 0 | 151,754 | 98.49 ± 0.11 | 0.9848 ± 0.0011 | 13.99 ± 4.57 | 69.47 ± 7.78 |
| `qubits` | Hybrid | `amplitude` | 2 | 2 | 139,186 | 98.48 ± 0.15 | 0.9847 ± 0.0015 | 10.38 ± 0.31 | 87.94 ± 2.61 |
| `qubits` | Hybrid | `amplitude` | 3 | 2 | 140,344 | 99.22 ± 0.12 | 0.9922 ± 0.0012 | 11.57 ± 2.75 | 97.11 ± 8.34 |
| `qubits` / `depth` / `encoding` | Hybrid | `amplitude` | 4 | 2 | 142,530 | **99.34 ± 0.09** | **0.9933 ± 0.0009** | 27.60 ± 17.86 | 107.65 ± 9.27 |
| `depth` | Hybrid | `amplitude` | 4 | 1 | 142,526 | 99.29 ± 0.05 | 0.9929 ± 0.0005 | 9.86 ± 0.21 | 96.74 ± 1.13 |
| `depth` | Hybrid | `amplitude` | 4 | 3 | 142,534 | 99.33 ± 0.04 | 0.9933 ± 0.0004 | 21.87 ± 17.48 | 131.22 ± 1.31 |
| `depth` | Hybrid | `amplitude` | 4 | 4 | 142,538 | 99.30 ± 0.03 | 0.9929 ± 0.0003 | 9.87 ± 0.22 | 145.39 ± 4.16 |
| `encoding` | Hybrid | `angle` | 4 | 2 | 73,270 | 98.97 ± 0.05 | 0.9896 ± 0.0004 | **33.31 ± 30.18** | 130.03 ± 0.99 |

#### STL-10 (`results/ablations/stl10/ablation_summary.csv`)

| Axis | Model | Encoding | Qubits | Layers | Params | Test Acc (%) | Macro F1 | PGD Robustness (%) | Avg Epoch (s) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline` | Classical | `none` | 0 | 0 | 1,687,306 | 38.76 ± 2.24 | 0.3528 ± 0.0371 | 9.03 ± 3.45 | 7.90 ± 0.96 |
| `qubits` | Hybrid | `amplitude` | 2 | 2 | 4,590,738 | 36.89 ± 8.01 | 0.3127 ± 0.1070 | **9.38 ± 3.93** | 8.48 ± 1.15 |
| `qubits` | Hybrid | `amplitude` | 3 | 2 | 4,594,968 | 51.85 ± 6.19 | 0.4965 ± 0.0718 | 5.28 ± 1.00 | 9.68 ± 1.23 |
| `qubits` / `depth` / `encoding` | Hybrid | `amplitude` | 4 | 2 | 4,603,298 | **62.45 ± 0.57** | 0.6170 ± 0.0068 | 4.48 ± 1.08 | 11.07 ± 2.25 |
| `depth` | Hybrid | `amplitude` | 4 | 1 | 4,603,294 | 59.33 ± 1.51 | 0.5798 ± 0.0116 | 4.85 ± 1.67 | 9.39 ± 1.76 |
| `depth` | Hybrid | `amplitude` | 4 | 3 | 4,603,302 | 62.24 ± 1.49 | **0.6171 ± 0.0157** | 4.98 ± 1.91 | 12.91 ± 1.90 |
| `depth` | Hybrid | `amplitude` | 4 | 4 | 4,603,306 | 60.00 ± 2.75 | 0.5932 ± 0.0254 | 4.62 ± 0.09 | 14.53 ± 1.80 |
| `encoding` | Hybrid | `angle` | 4 | 2 | 1,441,430 | 43.83 ± 3.59 | 0.4121 ± 0.0481 | 5.56 ± 2.22 | 10.09 ± 0.10 |

#### CIFAR-100 (`results/ablations/cifar100/ablation_summary.csv`)

| Axis | Model | Encoding | Qubits | Layers | Params | Test Acc (%) | Macro F1 | PGD Robustness (%) | Avg Epoch (s) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline` | Classical | `none` | 0 | 0 | 1,710,436 | 25.69 ± 2.35 | 0.2267 ± 0.0282 | 1.11 ± 0.29 | 37.55 ± 4.82 |
| `qubits` | Hybrid | `amplitude` | 2 | 2 | 1,158,380 | 13.86 ± 0.45 | 0.0826 ± 0.0015 | 0.61 ± 0.20 | 62.59 ± 9.68 |
| `qubits` | Hybrid | `amplitude` | 3 | 2 | 1,160,562 | 23.11 ± 0.52 | 0.1820 ± 0.0020 | 1.04 ± 0.05 | 74.54 ± 12.90 |
| `qubits` / `depth` / `encoding` | Hybrid | `amplitude` | 4 | 2 | 1,164,796 | 28.87 ± 0.31 | 0.2414 ± 0.0011 | **1.24 ± 0.14** | 86.71 ± 13.50 |
| `depth` | Hybrid | `amplitude` | 4 | 1 | 1,164,792 | 28.74 ± 0.02 | **0.2431 ± 0.0026** | 0.96 ± 0.02 | 71.52 ± 12.86 |
| `depth` | Hybrid | `amplitude` | 4 | 3 | 1,164,800 | 28.73 ± 0.31 | 0.2398 ± 0.0033 | 0.96 ± 0.07 | 96.45 ± 11.20 |
| `depth` | Hybrid | `amplitude` | 4 | 4 | 1,164,804 | **28.89 ± 0.39** | 0.2403 ± 0.0048 | 1.12 ± 0.07 | 111.00 ± 13.69 |
| `encoding` | Hybrid | `angle` | 4 | 2 | 633,072 | 17.75 ± 1.58 | 0.1322 ± 0.0165 | 0.66 ± 0.20 | 84.93 ± 12.06 |

### Key Cross-Dataset Ablation Takeaways

- **Qubit Width Drives Accuracy Most Strongly**: Moving from `2` to `4` qubits (`2^2 = 4` vs. `2^4 = 16` amplitude features) improves mean test accuracy across every dataset: `+0.86%` on MNIST (`98.48% -> 99.34%`), `+25.56%` on STL-10 (`36.89% -> 62.45%`), and `+15.01%` on CIFAR-100 (`13.86% -> 28.87%`).
- **2-Qubit Bottleneck Underperforms Classical on Harder Tasks**: With only `4` encoded state amplitudes (`2q`), STL-10 (`36.89%`) and CIFAR-100 (`13.86%`) lose substantial accuracy compared to `EnhancedClassicalCNN` (`38.76%` and `25.69%`). Only at `4` qubits does `EnhancedHybridModel` consistently beat the 10-epoch classical baseline across all 3 datasets.
- **Circuit Depth Plateaus Beyond 2 Layers While Compute Scales Linearly**: Accuracy changes minimally between `L=2` and `L=4` (MNIST `99.34% -> 99.30%`, STL-10 `62.45% -> 60.00%`, CIFAR-100 `28.87% -> 28.89%`), whereas average epoch runtime climbs steadily (`+35%` on MNIST, `+31%` on STL-10, `+28%` on CIFAR-100 from `L=2` to `L=4`).
- **Amplitude vs. Angle Encoding Trade-off**: `Angle` encoding cuts trainable parameters by ~49–69% (`73k` vs. `143k` on MNIST; `1.44M` vs. `4.60M` on STL-10; `633k` vs. `1.16M` on CIFAR-100) because the feature reducer outputs `4` scalars instead of `16`, but sacrifices `0.37%` accuracy on MNIST, `18.62%` on STL-10, and `11.12%` on CIFAR-100. Note also that on STL-10, the `4q` amplitude feature reducer (`pre_q_in=4096 -> 1024 -> 16`) uses ~2.73× more parameters than `EnhancedClassicalCNN` (`4.60M` vs. `1.69M`).
- **Adversarial Fragility & Simulation Scope**: All quantum layers run on PennyLane's classical `default.qubit` simulator (`1.2×–2.9×` slower per epoch than the classical CNN baseline). Under PGD attacks (`ε = 0.1`), robustness collapses below `10%` on STL-10 and below `1.3%` on CIFAR-100 for both classical and hybrid models, with high seed-to-seed variance on MNIST.
