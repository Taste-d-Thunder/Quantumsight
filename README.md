# ⚛️ QuantumSight — Hybrid Quantum-Classical Image Classification

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-orange.svg)](https://pytorch.org/)
[![PennyLane](https://img.shields.io/badge/PennyLane-0.32%2B-purple.svg)](https://pennylane.ai/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A modular, config-driven deep learning framework combining convolutional neural networks (CNNs) with parameterized variational quantum circuits (VQCs) for image classification, multi-seed ablation studies, adversarial robustness testing, and feature-space geometry analysis.

---

## 🧠 Overview

**QuantumSight** investigates the feasibility, representational geometry, and empirical behavior of hybrid quantum-classical neural network architectures (`EnhancedHybridModel`) against parameter-matched classical convolutional baselines (`EnhancedClassicalCNN`) across three computer vision benchmarks:

* **MNIST**: 10-class handwritten digits (`1×28×28`, grayscale)
* **CIFAR-100**: 100-class fine-grained natural images (`3×32×32`, RGB)
* **STL-10**: 10-class higher-resolution natural images (`3×96×96`, RGB)

The framework evaluates:
1. **Classification Performance**: Test accuracy, precision, recall, and macro F1 across 4-qubit amplitude and 2-qubit/4-qubit angle encodings.
2. **Feature-Space Geometry**: PCA explained variance, t-SNE embeddings, RBF-SVM decision boundaries, LDA separation, Silhouette scores, and confusion matrices.
3. **Adversarial Robustness**: Resilience under Projected Gradient Descent (PGD) attacks ($\epsilon = 0.1, \alpha = 0.01, 10$ steps via `torchattacks`).
4. **System Resource Telemetry**: Per-epoch training duration, CPU utilization, and memory footprint via `psutil` and `GPUtil`.
5. **Systematic Ablations**: Multi-seed sweeps (`mean ± std`) over qubit register width, variational circuit depth, and quantum encoding scheme.

---

## 🏛️ Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        QuantumSight Pipeline                           │
│                                                                        │
│   ┌────────────┐     ┌──────────────┐     ┌───────────┐                │
│   │   Input    │     │  Classical   │     │  Feature  │                │
│   │   Image    │────>│  CNN Trunk   │────>│  Reducer  │────┐           │
│   │ (C x H x W)│     │ (Conv + Pool)│     │(Dim Scale)│    │           │
│   └────────────┘     └──────────────┘     └───────────┘    │           │
│                                                            │           │
│   ┌────────────┐     ┌──────────────┐     ┌───────────┐    v           │
│   │   Class    │<────│ Classification│<───│ Parameter │  Quantum      │
│   │Prediction  │     │     Head     │     │    VQC    │  State         │
│   │  (Logits)  │     │ (Linear + BN)│     │(Entangle) │                │
│   └────────────┘     └──────────────┘     └───────────┘                │
└────────────────────────────────────────────────────────────────────────┘
```

* **Classical CNN Trunk**: Extracts spatial visual features (`Conv2d + BatchNorm2d + ReLU + MaxPool2d + AdaptiveAvgPool2d(4×4)`).
* **Feature Reducer**: Compresses feature maps to $2^n$ (`Linear -> ReLU -> Linear -> Softmax`) for amplitude encoding or $n$ (`Linear -> ReLU -> Linear -> Tanh`) for angle encoding.
* **Variational Quantum Circuit (VQC)**: Encodes features onto PennyLane `default.qubit` wires via `AmplitudeEmbedding` or `AngleEmbedding(rotation='Y')`, applies trainable `BasicEntanglerLayers`, and measures Pauli-$Z$ expectation values (`qml.expval(qml.PauliZ(i))`) wrapped in `pennylane.qnn.TorchLayer`.
* **Classification Head**: Maps $n$ quantum expectation values through `Linear(n -> 128) -> BatchNorm1d -> ReLU -> Dropout(0.3) -> Linear(128 -> C)` into output class logits.

### Training Hyperparameters (`scripts/train.py`)
* **Hybrid**: `AdamW` (`lr=0.001`, `weight_decay=0.01`), `OneCycleLR` (`max_lr=0.002`, `pct_start=0.3`), gradient norm clipping (`1.0`).
* **Classical**: `Adam` (`lr=0.003`, `weight_decay=0.005`), `CosineAnnealingWarmRestarts` (`T_0=5`, `eta_min=1e-5`).
* **Loss**: `CrossEntropyLoss(label_smoothing=0.1)`.

---

## 📁 Repository Structure

```
Quantumsight/
├── configs/
│   ├── __init__.py
│   └── config.py               # Central experiment (mnist_4q, cifar100_4q, stl10_4q, mnist_2q_angle) & dataset registry
├── src/
│   ├── __init__.py
│   ├── data/
│   │   ├── __init__.py
│   │   └── data_loader.py      # Automated dataset downloading, 80/20 train/val splits, transforms
│   ├── models/
│   │   ├── __init__.py
│   │   ├── classical_model.py  # EnhancedClassicalCNN baselines
│   │   └── hybrid_model.py     # EnhancedHybridModel CNN-VQC architectures
│   ├── quantum/
│   │   ├── __init__.py
│   │   ├── device.py           # PennyLane default.qubit device factory
│   │   ├── encodings.py        # Batch-safe amplitude_circuit and angle_circuit definitions
│   │   └── quantum_circuit.py  # Standalone quantum circuit and device helpers
│   ├── training/
│   │   ├── __init__.py
│   │   ├── metrics.py          # Precision, Recall, Macro/Micro F1 computations
│   │   └── trainer.py          # Training, validation, and checkpoint saving routines
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── adversarial.py      # PGD adversarial robustness evaluation
│   │   └── resource_tracker.py # Epoch time, CPU, RAM, and GPU profiling
│   └── visualization/
│       ├── __init__.py
│       └── visualizer.py       # Curves, confusion matrices, PCA/t-SNE, RBF-SVM boundaries, circuits
├── scripts/
│   ├── train.py                # Main CLI training & benchmarking entry-point
│   ├── evaluate.py             # Saved checkpoint test-split evaluation script
│   └── ablations.py            # Multi-seed ablation suite (qubits, depth, encoding)
├── presentation/
│   ├── index.html              # Interactive 8-slide "Quantum Obsidian" HTML5 keynote deck
│   ├── styles.css              # Glassmorphic theme, transitions, and responsive layout
│   ├── app.js                  # Persistent Bloch sphere canvas, signal animations, plot switchers
│   └── assets/                 # High-DPI benchmark plots and repository QR SVG
├── notebooks/
│   └── demo.ipynb              # Interactive walkthrough notebook
├── code/                       # Standalone single-file experiment scripts and notebook
├── docs/
│   ├── figures/                # Pre-computed PDF benchmark plots (MNIST, CIFAR-100, STL-10)
│   └── paper.pdf               # Technical manuscript
├── results/                    # Generated experiment plots, checkpoints, and ablation CSVs
├── paper.pdf                   # Root copy of the project technical paper
├── .gitignore
└── requirements.txt
```

---

## ⚙️ Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Taste-d-Thunder/Quantumsight.git
   cd Quantumsight
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## 🚀 Usage

### 1. Training Experiments

Run any registered experiment from `configs/config.py`:

```bash
# MNIST with 4-qubit amplitude encoding (50 epochs)
python scripts/train.py --experiment mnist_4q

# CIFAR-100 with 4-qubit amplitude encoding (50 epochs)
python scripts/train.py --experiment cifar100_4q

# STL-10 with 4-qubit amplitude encoding (50 epochs)
python scripts/train.py --experiment stl10_4q

# MNIST with 2-qubit angle encoding (10 epochs)
python scripts/train.py --experiment mnist_2q_angle
```

Training saves best validation/test checkpoints (`.pth`) and diagnostic figures under `results/<experiment_name>/`.

### 2. Evaluating a Saved Checkpoint

Evaluate any saved checkpoint on the unseen test split:

```bash
python scripts/evaluate.py --experiment mnist_4q --model hybrid --checkpoint best_hybrid_test_MNIST.pth
python scripts/evaluate.py --experiment cifar100_4q --model hybrid --checkpoint best_hybrid_test_CIFAR100.pth
python scripts/evaluate.py --experiment stl10_4q --model hybrid --checkpoint best_hybrid_test_STL10.pth
```

### 3. Running Systematic Ablation Studies

Run multi-seed ablation sweeps across qubit register width (`--qubits`), circuit depth (`--layers`), and encoding (`amplitude` vs. `angle`):

```bash
# Full MNIST ablation sweep across 3 seeds (10 epochs each)
python scripts/ablations.py --dataset MNIST --ablation all --epochs 10 --seeds 42 0 1

# Sweep only qubit counts on STL-10
python scripts/ablations.py --dataset STL10 --ablation qubits --qubits 2 3 4 --epochs 20

# Resume interrupted ablation runs from ablation_results.csv
python scripts/ablations.py --dataset MNIST --ablation all --epochs 10 --seeds 42 0 1 --resume
```

Outputs per-run records (`ablation_results.csv`), aggregated statistics (`ablation_summary.csv`), checkpoints, and comparison plots (`ablation_qubits.png`, `ablation_depth.png`, `ablation_encoding.png`) under `results/ablations/<dataset>/`.

### 4. Interactive Keynote Presentation & Notebook

* **8-Slide Keynote Deck**: Open `presentation/index.html` directly in Chrome or Edge (`F` for fullscreen, `←`/`→` or `Space` to navigate, `G` for slide grid, click any plot to zoom).
* **Jupyter Walkthrough**:
  ```bash
  jupyter notebook notebooks/demo.ipynb
  ```

---

## 📊 Benchmark Results

### Main Dataset Benchmarks

| Experiment | Config | Classical Test Acc (F1) | Hybrid Test Acc (F1) | Test Gain | Val Benchmark (Hybrid vs. Classical) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `mnist_4q` | 4q Amplitude · 50 ep | 98.26% (`0.9826`) | **99.55%** (`0.9955`) | **+1.29%** | ~99.4% vs. ~98.2% |
| `mnist_2q_angle` | 2q Angle · 10 ep | **98.50%** (`0.9850`) | 96.32% (`0.9629`) | -2.18% | 32.70% vs. 11.06% PGD robustness |
| `cifar100_4q` | 4q Amplitude · 50 ep | 33.34% (`0.3076`) | **45.55%** (`0.4488`) | **+12.21%** | ~41.7% vs. ~32.3% |
| `stl10_4q` | 4q Amplitude · 50 ep | 58.95% (`0.5780`) | **74.44%** (`0.7468`) | **+15.49%** | ~74.1% vs. ~63.8% |

### MNIST Multi-Seed Ablation Summary (3 Seeds: `42, 0, 1`, 10 Epochs)

Generated in `results/ablations/mnist/ablation_summary.csv`:

| Ablation | Model | Encoding | Qubits | Layers | Params | Test Acc (mean ± std) | Macro F1 (mean ± std) | PGD Robustness (%) | Avg Epoch (s) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `baseline` | Classical | `none` | 0 | 0 | 151,754 | 98.49% ± 0.11 | 0.9848 ± 0.0011 | 13.99 ± 4.57 | 69.47 ± 7.78 |
| `qubits` | Hybrid | `amplitude` | 2 | 2 | 139,186 | 98.48% ± 0.15 | 0.9847 ± 0.0015 | 10.38 ± 0.31 | 87.94 ± 2.61 |
| `qubits` | Hybrid | `amplitude` | 3 | 2 | 140,344 | 99.22% ± 0.12 | 0.9922 ± 0.0012 | 11.57 ± 2.75 | 97.11 ± 8.34 |
| `qubits` / `depth` / `encoding` | Hybrid | `amplitude` | 4 | 2 | 142,530 | **99.34% ± 0.09** | **0.9933 ± 0.0009** | 27.60 ± 17.86 | 107.65 ± 9.27 |
| `depth` | Hybrid | `amplitude` | 4 | 1 | 142,526 | 99.29% ± 0.05 | 0.9929 ± 0.0005 | 9.86 ± 0.21 | 96.74 ± 1.13 |
| `depth` | Hybrid | `amplitude` | 4 | 3 | 142,534 | 99.33% ± 0.04 | 0.9933 ± 0.0004 | 21.87 ± 17.48 | 131.22 ± 1.31 |
| `depth` | Hybrid | `amplitude` | 4 | 4 | 142,538 | 99.30% ± 0.03 | 0.9929 ± 0.0003 | 9.87 ± 0.22 | 145.39 ± 4.16 |
| `encoding` | Hybrid | `angle` | 4 | 2 | 73,270 | 98.97% ± 0.05 | 0.9896 ± 0.0004 | **33.31 ± 30.18** | 130.03 ± 0.99 |

---

## 🔮 Completed Roadmap

- [x] Central configuration and dataset registry (`configs/config.py`)
- [x] Batch-safe quantum circuit encodings and simulator factory (`src/quantum/`)
- [x] Classical baseline and hybrid neural architectures (`src/models/`)
- [x] Training routines, label smoothing, and macro/micro metrics tracking (`src/training/`)
- [x] PGD adversarial robustness testing (`src/utils/adversarial.py`)
- [x] Resource profiling suite (`src/utils/resource_tracker.py`)
- [x] Diagnostic visualization suite and feature projections (`src/visualization/`)
- [x] Automated data loader factory (`src/data/`)
- [x] Experiment training, checkpoint evaluation, and multi-seed ablation CLI scripts (`scripts/`)
- [x] Interactive demonstration notebook (`notebooks/demo.ipynb`)
- [x] Interactive 8-slide HTML5 keynote presentation (`presentation/`)
- [x] Benchmark figures and technical paper (`docs/`, `paper.pdf`)

---

## 📜 License

This project is licensed under the **MIT License**.
