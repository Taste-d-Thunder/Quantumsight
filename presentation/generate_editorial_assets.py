"""Generate bespoke Editorial Swiss / Canva-theme 3D assets for QuantumSight PPTX.

Palette:
  Canvas   : #EFEFED (Alabaster) with #E4E4E0 flowing ribbon curves
  Ink      : #111111 (Architectural Charcoal / Black)
  Accent   : #FF4800 (Electric Vermilion)
  Slate    : #64748B / #94A3B8
"""
import os
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE_DIR, "editorial_assets")
os.makedirs(OUT, exist_ok=True)


def make_editorial_bg():
    """Alabaster #EFEFED canvas with smooth silky organic #E5E5E1 flowing S-ribbons."""
    W, H = 1920, 1080
    img = Image.new("RGB", (W, H), (0xEF, 0xEF, 0xED))
    draw = ImageDraw.Draw(img)
    r = 42

    for t in np.linspace(0, 1, 900):
        x = int(560 - 380 * np.sin(t * np.pi * 1.05) + 140 * t)
        y = int(-60 + t * 560)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(0xE4, 0xE4, 0xE0))

    r2 = 46
    for t in np.linspace(0, 1, 900):
        x = int(1320 + 250 * np.sin(t * np.pi * 1.25))
        y = int(420 + t * 760)
        draw.ellipse([x - r2, y - r2, x + r2, y + r2], fill=(0xE4, 0xE4, 0xE0))

    img.save(os.path.join(OUT, "editorial_bg.png"))


def make_mono_quantum_arch_panel():
    """High-contrast monochrome B&W 3D perspective architectural lattice for dark hero overlay."""
    fig = plt.figure(figsize=(8.0, 4.6), dpi=240)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor("#0A0A0B")
    ax.set_facecolor("#0A0A0B")

    # Perspective architectural pillars & quantum grid planes
    x = np.linspace(-3, 3, 24)
    y = np.linspace(-3, 3, 24)
    X, Y = np.meshgrid(x, y)
    Z1 = 0.35 * np.sin(1.4 * X) * np.cos(1.4 * Y)
    Z2 = 1.6 + 0.25 * np.cos(1.2 * X + 0.8 * Y)

    ax.plot_wireframe(X, Y, Z1, color="#52525B", linewidth=0.7, alpha=0.85)
    ax.plot_wireframe(X, Y, Z2, color="#D4D4D8", linewidth=0.55, alpha=0.45)

    # Vertical architectural columns
    for px, py in [(-2.2, -1.8), (-0.8, -2.0), (0.8, -1.5), (2.1, -1.2), (-1.5, 1.4), (1.4, 1.6)]:
        ax.plot([px, px], [py, py], [-0.8, 2.2], color="#F4F4F5", linewidth=2.2, alpha=0.55)

    ax.view_init(elev=18, azim=-48)
    ax.set_axis_off()
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    plt.savefig(os.path.join(OUT, "mono_quantum_arch_panel.png"), dpi=240, facecolor="#0A0A0B")
    plt.close(fig)


def make_bloch_editorial(dark_card: bool = False):
    """Render 3D Bloch sphere in Architectural Charcoal + Electric Vermilion."""
    bg = "#121316" if dark_card else "#EFEFED"
    ring_col = "#A1A1AA" if dark_card else "#1F2937"
    merid_col = "#52525B" if dark_card else "#94A3B8"
    txt_col = "#F8FAFC" if dark_card else "#111111"
    fname = "bloch_3d_dark_mono.png" if dark_card else "bloch_3d_editorial.png"

    fig = plt.figure(figsize=(5.6, 5.6), dpi=280)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)

    u = np.linspace(0, 2 * np.pi, 48)
    v = np.linspace(0, np.pi, 32)
    xs = np.outer(np.cos(u), np.sin(v))
    ys = np.outer(np.sin(u), np.sin(v))
    zs = np.outer(np.ones_like(u), np.cos(v))
    ax.plot_surface(xs, ys, zs, color="#27272A" if dark_card else "#D6D6D2", alpha=0.14, shade=True)
    ax.plot_wireframe(xs, ys, zs, rstride=4, cstride=4, color=merid_col, linewidth=0.45, alpha=0.35)

    # Equator and prime meridian
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(t), np.sin(t), np.zeros_like(t), color=ring_col, linewidth=1.8)
    ax.plot(np.cos(t), np.zeros_like(t), np.sin(t), color=merid_col, linewidth=1.1, linestyle="--")
    ax.plot(np.zeros_like(t), np.cos(t), np.sin(t), color=merid_col, linewidth=1.1, linestyle="--")

    # Axes & labels
    ax.plot([0, 0], [0, 0], [-1.18, 1.18], color=merid_col, linewidth=1.0, linestyle=":")
    ax.plot([-1.18, 1.18], [0, 0], [0, 0], color=merid_col, linewidth=1.0, linestyle=":")
    ax.text(0, 0, 1.30, "|0⟩", color=txt_col, fontsize=13, fontweight="bold", ha="center")
    ax.text(0, 0, -1.36, "|1⟩", color=txt_col, fontsize=13, fontweight="bold", ha="center")

    # Vermilion state vector |ψ⟩
    vx, vy, vz = 0.58, 0.42, 0.69
    ax.quiver(0, 0, 0, vx, vy, vz, color="#FF4800", linewidth=3.4, arrow_length_ratio=0.18)
    ax.scatter([vx], [vy], [vz], color="#FF4800", s=70, edgecolors=txt_col, linewidths=1.2)
    ax.text(vx + 0.12, vy + 0.08, vz + 0.10, "|ψ⟩", color="#FF4800", fontsize=14, fontweight="bold")

    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-1.2, 1.2)
    ax.set_zlim(-1.2, 1.2)
    ax.set_box_aspect([1, 1, 1])
    ax.view_init(elev=22, azim=38)
    ax.set_axis_off()
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    plt.savefig(os.path.join(OUT, fname), dpi=280, facecolor=bg if dark_card else "none", transparent=not dark_card)
    plt.close(fig)


def make_orbit_ring_editorial():
    """Minimalist geometric orbit ring in charcoal + vermilion nodes (transparent PNG)."""
    size = 900
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2

    # Outer broken arcs (charcoal & vermilion)
    for r, col, w, spans in [
        (415, (0x11, 0x11, 0x11, 200), 4, [(12, 78), (105, 168), (195, 258), (285, 348)]),
        (372, (0xFF, 0x48, 0x00, 220), 3, [(35, 115), (155, 230), (265, 340)]),
        (332, (0x64, 0x74, 0x8B, 140), 2, [(0, 360)]),
    ]:
        bbox = [c - r, c - r, c + r, c + r]
        for a0, a1 in spans:
            draw.arc(bbox, start=a0, end=a1, fill=col, width=w)

    for deg in [0, 90, 180, 270]:
        rad = np.deg2rad(deg)
        nx, ny = int(c + 415 * np.cos(rad)), int(c + 415 * np.sin(rad))
        draw.ellipse([nx - 10, ny - 10, nx + 10, ny + 10], fill=(0xFF, 0x48, 0x00, 255), outline=(0x11, 0x11, 0x11, 255), width=3)

    img.save(os.path.join(OUT, "orbit_ring_editorial.png"))


def make_hilbert_editorial():
    """3D Hilbert interference surface in vermilion & charcoal on alabaster."""
    fig = plt.figure(figsize=(6.4, 4.8), dpi=260)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor("#EFEFED")
    ax.set_facecolor("#EFEFED")

    x = np.linspace(-2.5, 2.5, 42)
    y = np.linspace(-2.5, 2.5, 42)
    X, Y = np.meshgrid(x, y)
    R = np.sqrt(X**2 + Y**2)
    Z = np.exp(-0.28 * R**2) * np.cos(2.1 * R) + 0.18 * np.sin(1.4 * X) * np.cos(1.4 * Y)

    # Classical flat baseline grid below
    Zc = -0.65 * np.ones_like(X)
    ax.plot_wireframe(X, Y, Zc, rstride=5, cstride=5, color="#94A3B8", linewidth=0.65, alpha=0.55)
    # Quantum surface
    ax.plot_surface(X, Y, Z, cmap="YlOrRd", alpha=0.78, edgecolor="#111111", linewidth=0.22)

    ax.view_init(elev=28, azim=-42)
    ax.set_axis_off()
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    plt.savefig(os.path.join(OUT, "hilbert_3d_editorial.png"), dpi=260, transparent=True)
    plt.close(fig)


def _draw_3d_bar(ax, x, y, dx, dy, dz, color, edgecolor):
    xx = [x, x + dx, x + dx, x]
    yy = [y, y, y + dy, y + dy]
    verts = [
        list(zip(xx, yy, [0]*4)),
        list(zip(xx, yy, [dz]*4)),
        [(x, y, 0), (x + dx, y, 0), (x + dx, y, dz), (x, y, dz)],
        [(x, y + dy, 0), (x + dx, y + dy, 0), (x + dx, y + dy, dz), (x, y + dy, dz)],
        [(x, y, 0), (x, y + dy, 0), (x, y + dy, dz), (x, y, dz)],
        [(x + dx, y, 0), (x + dx, y + dy, 0), (x + dx, y + dy, dz), (x + dx, y, dz)],
    ]
    poly = Poly3DCollection(verts, facecolors=color, edgecolors=edgecolor, linewidths=0.8, alpha=0.92)
    ax.add_collection3d(poly)


def make_3d_bench_and_ablation():
    """Render Editorial 3D bar charts for Benchmark Results and 3-Seed Ablation."""
    # 1) Benchmark 3D bars
    fig = plt.figure(figsize=(7.2, 4.9), dpi=280)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor("#EFEFED")
    ax.set_facecolor("#EFEFED")

    labels = ["MNIST\n4q", "MNIST\n2q", "CIFAR\n100", "STL-10\n4q"]
    hyb = [99.55, 96.32, 45.54, 74.44]
    cls = [98.26, 98.50, 33.34, 58.95]

    for i, (hv, cv) in enumerate(zip(hyb, cls)):
        x0 = i * 2.1
        _draw_3d_bar(ax, x0, 0.2, 0.72, 0.65, hv, "#FF4800", "#111111")
        _draw_3d_bar(ax, x0, 1.55, 0.72, 0.65, cv, "#1F2937", "#0F172A")
        ax.text(x0 + 0.36, 0.52, hv + 5.5, f"{hv:.1f}%", color="#D93800", fontsize=8.5, fontweight="bold", ha="center", zorder=50)
        ax.text(x0 + 0.36, 1.87, cv + 5.5, f"{cv:.1f}%", color="#111111", fontsize=8.5, fontweight="bold", ha="center", zorder=50)

    ax.set_xlim(-0.4, 7.6)
    ax.set_ylim(-0.1, 2.7)
    ax.set_zlim(0, 118)
    ax.set_xticks([i * 2.1 + 0.36 for i in range(4)])
    ax.set_xticklabels(labels, fontsize=8.8, fontweight="bold", color="#111111")
    ax.set_yticks([0.52, 1.87])
    ax.set_yticklabels(["Hybrid", "Classical"], fontsize=8.8, fontweight="bold", color="#111111")
    ax.set_zlabel("Test Accuracy (%)", fontsize=8.5, color="#334155")
    ax.xaxis.pane.set_facecolor((0.92, 0.92, 0.90, 0.7))
    ax.yaxis.pane.set_facecolor((0.88, 0.88, 0.86, 0.7))
    ax.zaxis.pane.set_facecolor((0.85, 0.85, 0.83, 0.6))
    ax.view_init(elev=27, azim=-36)
    plt.subplots_adjust(left=0.04, right=0.92, top=0.96, bottom=0.08)
    plt.savefig(os.path.join(OUT, "bench_3d_bars_editorial.png"), dpi=280, facecolor="#EFEFED")
    plt.close(fig)

    # 2) Ablation 3D bars (MNIST 3-seed)
    fig = plt.figure(figsize=(5.8, 4.4), dpi=280)
    ax = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor("#EFEFED")
    ax.set_facecolor("#EFEFED")

    bars = [
        (0.0, 0.0, 98.49, "Cls\n98.5", "#334155"),
        (1.6, 0.0, 98.48, "2q\n98.5", "#64748B"),
        (3.2, 0.0, 99.22, "3q\n99.2", "#EA580C"),
        (4.8, 0.0, 99.34, "4q2L\n99.3", "#FF4800"),
        (0.0, 1.8, 99.29, "1L\n99.3", "#FB923C"),
        (1.6, 1.8, 99.33, "3L\n99.3", "#F97316"),
        (3.2, 1.8, 99.30, "4L\n99.3", "#C2410C"),
        (4.8, 1.8, 98.97, "Ang\n99.0", "#111111"),
    ]
    for bx, by, val, lbl, col in bars:
        h = val - 97.5
        _draw_3d_bar(ax, bx, by, 0.78, 0.78, h, col, "#111111")
        ax.text(bx + 0.39, by + 0.39, h + 0.16, lbl, color="#111111", fontsize=7.6, fontweight="bold", ha="center", zorder=50)

    ax.set_xlim(-0.3, 6.0)
    ax.set_ylim(-0.3, 3.0)
    ax.set_zlim(0, 2.55)
    ax.set_zticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_zticklabels(["97.5%", "98.0%", "98.5%", "99.0%", "99.5%"], fontsize=7.5, color="#334155")
    ax.set_xticks([])
    ax.set_yticks([0.39, 2.19])
    ax.set_yticklabels(["Qubits", "Depth / Enc"], fontsize=8.2, fontweight="bold", color="#111111")
    ax.xaxis.pane.set_facecolor((0.92, 0.92, 0.90, 0.7))
    ax.yaxis.pane.set_facecolor((0.88, 0.88, 0.86, 0.7))
    ax.zaxis.pane.set_facecolor((0.85, 0.85, 0.83, 0.6))
    ax.view_init(elev=28, azim=-52)
    plt.subplots_adjust(left=0.04, right=0.90, top=0.95, bottom=0.08)
    plt.savefig(os.path.join(OUT, "ablation_3d_bars_editorial.png"), dpi=280, facecolor="#EFEFED")
    plt.close(fig)

    # 3) Paper Abstract vs QuantumSight Grouped Bars (Editorial Light Theme)
    fig, ax = plt.subplots(figsize=(7.6, 4.3), dpi=300)
    fig.patch.set_facecolor("#EFEFED")
    ax.set_facecolor("#EFEFED")
    datasets = ["MNIST\n(10 cls)", "CIFAR-100\n(100 cls)", "STL-10\n(10 cls)"]
    paper_h = [99.38, 41.69, 74.05]
    paper_c = [98.21, 32.25, 63.76]
    ours_h  = [99.55, 45.54, 74.44]
    ours_c  = [98.26, 33.34, 58.95]
    x = np.arange(3)
    w = 0.19
    b1 = ax.bar(x - 1.5*w, paper_h, w, label="Paper Hybrid (Abstract)", color="#FB923C", edgecolor="#111111", linewidth=0.7)
    b2 = ax.bar(x - 0.5*w, paper_c, w, label="Paper Classical (Abstract)", color="#94A3B8", edgecolor="#111111", linewidth=0.7)
    b3 = ax.bar(x + 0.5*w, ours_h,  w, label="QuantumSight Hybrid (Test)", color="#FF4800", edgecolor="#111111", linewidth=0.9)
    b4 = ax.bar(x + 1.5*w, ours_c,  w, label="QuantumSight Classical (Test)", color="#111111", edgecolor="#111111", linewidth=0.9)
    for bars, col in [(b1, "#C2410C"), (b2, "#475569"), (b3, "#FF4800"), (b4, "#111111")]:
        for bar in bars:
            hv = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, hv + 1.3, f"{hv:.1f}%", ha="center", va="bottom", fontsize=7.6, color=col, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(datasets, color="#111111", fontsize=10, fontweight="bold")
    ax.set_ylabel("Accuracy (%)", color="#111111", fontsize=10, fontweight="bold")
    ax.set_ylim(0, 114)
    ax.tick_params(axis="y", colors="#334155", labelsize=9)
    ax.grid(axis="y", color="#D4D4CE", linestyle="--", linewidth=0.8)
    ax.set_axisbelow(True)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#111111")
    ax.set_title("Paper Abstract vs. QuantumSight Test Evaluation", color="#111111", fontsize=11.5, fontweight="bold", pad=12)
    leg = ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.8, ncol=2)
    for txt in leg.get_texts():
        txt.set_color("#111111")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "paper_vs_ours_editorial.png"), dpi=300, facecolor="#EFEFED")
    plt.close(fig)


if __name__ == "__main__":
    make_editorial_bg()
    make_mono_quantum_arch_panel()
    make_bloch_editorial(dark_card=False)
    make_bloch_editorial(dark_card=True)
    make_orbit_ring_editorial()
    make_hilbert_editorial()
    make_3d_bench_and_ablation()
    print("Generated all Editorial 3D assets in:", OUT)
