"""Generate theme-matched 3D isometric Classical CNN Architecture diagrams for Slide 7.

Outputs:
  - presentation/editorial_assets/cnn_arch_editorial.png (Editorial Canva theme)
  - presentation/pptx_assets/cnn_arch_obsidian.png       (Dark Quantum Obsidian theme)
"""
import os
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, FancyArrowPatch

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_IMG = r"C:\Users\kalya\OneDrive\Pictures\Wp\WhatsApp Image 2026-12-05 at 10.24.05 PM.jpeg"
OUT_ED = os.path.join(BASE_DIR, "editorial_assets", "cnn_arch_editorial.png")
OUT_OB = os.path.join(BASE_DIR, "pptx_assets", "cnn_arch_obsidian.png")


def extract_thumbnails(ref_path):
    """Extract crisp MNIST, CIFAR-100, and STL-10 thumbnails from the reference image."""
    im = np.array(Image.open(ref_path).convert("RGB"))
    # Rough bounding slices then trim white margin cleanly
    slices = [
        (48, 176, 28, 165),   # MNIST 7
        (222, 351, 28, 165),  # CIFAR-100
        (397, 526, 28, 165),  # STL-10
    ]
    thumbs = []
    for r0, r1, c0, c1 in slices:
        patch = im[r0:r1, c0:c1]
        # Exclude white margins (use tighter threshold + 2px inset to strip JPEG edge)
        mask = np.any(patch < 225, axis=-1)
        rs = np.where(mask.any(axis=1))[0]
        cs = np.where(mask.any(axis=0))[0]
        if len(rs) and len(cs):
            r_a, r_b = min(rs[0] + 2, len(patch) - 1), max(rs[-1] - 1, rs[0] + 2)
            c_a, c_b = min(cs[0] + 2, patch.shape[1] - 1), max(cs[-1] - 1, cs[0] + 2)
            patch = patch[r_a:r_b, c_a:c_b]
        thumbs.append(patch)
    return thumbs


def draw_iso_prism(ax, x, y, w, h, d_x, d_y, front_c, top_c, side_c, edge_c, lw=1.4):
    """Draw a sharp 3D isometric tensor prism (front, top, right face)."""
    front = Polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                    closed=True, facecolor=front_c, edgecolor=edge_c, linewidth=lw, zorder=4)
    top = Polygon([(x, y + h), (x + w, y + h), (x + w + d_x, y + h + d_y), (x + d_x, y + h + d_y)],
                  closed=True, facecolor=top_c, edgecolor=edge_c, linewidth=lw, zorder=4)
    side = Polygon([(x + w, y), (x + w + d_x, y + d_y), (x + w + d_x, y + h + d_y), (x + w, y + h)],
                   closed=True, facecolor=side_c, edgecolor=edge_c, linewidth=lw, zorder=4)
    ax.add_patch(front)
    ax.add_patch(top)
    ax.add_patch(side)


def render_diagram(theme: str, out_path: str, thumbs):
    if theme == "editorial":
        bg = "#EFEFED"
        card_bg = "#FFFFFF"
        card_edge = "#1E293B"
        head_bg = "#FFF1EC"
        head_edge = "#FF4800"
        text_main = "#111111"
        text_sub = "#334155"
        text_muted = "#64748B"
        accent_1 = "#1E293B"
        accent_2 = "#FF4800"
        badge_input = "#111111"
        badge_conv = "#1E293B"
        badge_head = "#FF4800"
        # Isometric prisms (slate-blue/charcoal for conv1-3, dark coral for head bars)
        p1 = ("#E2E8F0", "#F8FAFC", "#94A3B8", "#1E293B")
        p2 = ("#CBD5E1", "#E2E8F0", "#64748B", "#1E293B")
        p3 = ("#94A3B8", "#CBD5E1", "#475569", "#1E293B")
        flat_c = "#1E293B"
        bar_base = "#CBD5E1"
        bar_hi = "#FF4800"
        arrow_c = "#334155"
    else:
        bg = "#070B14"
        card_bg = "#0D1322"
        card_edge = "#22D3EE"
        head_bg = "#17112B"
        head_edge = "#A855F7"
        text_main = "#F8FAFC"
        text_sub = "#CBD5E1"
        text_muted = "#94A3B8"
        accent_1 = "#00E5FF"
        accent_2 = "#A855F7"
        badge_input = "#334155"
        badge_conv = "#0891B2"
        badge_head = "#8B5CF6"
        p1 = ("#164E63", "#22D3EE", "#0E7490", "#67E8F9")
        p2 = ("#155E75", "#06B6D4", "#0C4A6E", "#22D3EE")
        p3 = ("#0E7490", "#22D3EE", "#083344", "#00E5FF")
        flat_c = "#00E5FF"
        bar_base = "#312E81"
        bar_hi = "#A855F7"
        arrow_c = "#94A3B8"

    fig = plt.figure(figsize=(16.0, 7.2), dpi=200, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=bg)
    ax.set_xlim(0, 16.0)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    # 1. INPUT STACK (x = 0.35 .. 1.65)
    input_specs = [
        (5.45, "MNIST", thumbs[0]),
        (3.80, "CIFAR-100", thumbs[1]),
        (2.15, "STL-10", thumbs[2]),
    ]
    for y0, lbl, img in input_specs:
        ax.imshow(img, extent=[0.42, 1.54, y0, y0 + 1.12], aspect="auto", zorder=3)
        rect = FancyBboxPatch((0.42, y0), 1.12, 1.12, boxstyle="round,pad=0.0,rounding_size=0.04",
                              facecolor="none", edgecolor=text_muted, linewidth=0.9, zorder=4)
        ax.add_patch(rect)
        ax.text(0.98, y0 - 0.24, lbl, ha="center", va="center", fontsize=12.5,
                fontweight="medium", color=text_sub)
        # Arrow into Conv block 1 left boundary
        arr = FancyArrowPatch((1.62, y0 + 0.56), (2.20, 4.37),
                              arrowstyle="-|>,head_length=6.5,head_width=4.0",
                              color=arrow_c, linewidth=1.6, zorder=5)
        ax.add_patch(arr)

    # 2. CONV BLOCK 1 (x = 2.22 .. 4.92)
    c1 = FancyBboxPatch((2.22, 1.98), 2.70, 4.78, boxstyle="round,pad=0.02,rounding_size=0.16",
                        facecolor=card_bg, edgecolor=card_edge, linewidth=1.6, zorder=2)
    ax.add_patch(c1)
    ax.text(3.57, 6.46, "14×14×32", ha="center", va="center", fontsize=13.5, fontweight="bold", color=text_main, zorder=5)
    draw_iso_prism(ax, 3.12, 3.68, 0.42, 2.28, 0.42, 0.34, *p1, lw=1.4)
    ax.text(3.57, 2.86, "Conv 3×3 · 32", ha="center", va="center", fontsize=13.0, fontweight="bold", color=text_main, zorder=5)
    ax.text(3.57, 2.40, "BN · ReLU · MaxPool", ha="center", va="center", fontsize=12.0, color=text_sub, zorder=5)

    # Arrow Conv1 -> Conv2
    ax.add_patch(FancyArrowPatch((4.96, 4.45), (5.38, 4.45),
                                 arrowstyle="-|>,head_length=6.5,head_width=4.0",
                                 color=arrow_c, linewidth=1.8, zorder=5))

    # 3. CONV BLOCK 2 (x = 5.40 .. 8.10)
    c2 = FancyBboxPatch((5.40, 1.98), 2.70, 4.78, boxstyle="round,pad=0.02,rounding_size=0.16",
                        facecolor=card_bg, edgecolor=card_edge, linewidth=1.6, zorder=2)
    ax.add_patch(c2)
    ax.text(6.75, 6.46, "7×7×64", ha="center", va="center", fontsize=13.5, fontweight="bold", color=text_main, zorder=5)
    draw_iso_prism(ax, 6.26, 4.02, 0.68, 1.65, 0.42, 0.34, *p2, lw=1.4)
    ax.text(6.75, 2.86, "Conv 3×3 · 64", ha="center", va="center", fontsize=13.0, fontweight="bold", color=text_main, zorder=5)
    ax.text(6.75, 2.40, "BN · ReLU · MaxPool", ha="center", va="center", fontsize=12.0, color=text_sub, zorder=5)

    # Arrow Conv2 -> Pool+Flatten
    ax.add_patch(FancyArrowPatch((8.14, 4.45), (8.60, 4.45),
                                 arrowstyle="-|>,head_length=6.5,head_width=4.0",
                                 color=arrow_c, linewidth=1.8, zorder=5))

    # 4. POOL + FLATTEN (x = 8.60 .. 10.42)
    ax.text(9.08, 5.45, "4×4×64", ha="center", va="center", fontsize=13.0, fontweight="bold", color=text_main, zorder=5)
    draw_iso_prism(ax, 8.68, 3.98, 0.56, 0.94, 0.32, 0.26, *p3, lw=1.4)
    ax.add_patch(FancyArrowPatch((9.56, 4.45), (9.84, 4.45),
                                 arrowstyle="-|>,head_length=5.5,head_width=3.5",
                                 color=arrow_c, linewidth=1.6, zorder=5))
    ax.text(10.02, 6.08, "1024", ha="center", va="center", fontsize=13.0, fontweight="bold", color=text_main, zorder=5)
    flat_bar = FancyBboxPatch((9.88, 3.12), 0.28, 2.66, boxstyle="round,pad=0.0,rounding_size=0.03",
                              facecolor=flat_c, edgecolor=card_edge, linewidth=1.0, zorder=4)
    ax.add_patch(flat_bar)
    ax.text(9.35, 2.86, "AvgPool 4×4", ha="center", va="center", fontsize=12.5, fontweight="medium", color=text_sub, zorder=5)
    ax.text(9.35, 2.40, "Flatten", ha="center", va="center", fontsize=12.5, fontweight="medium", color=text_sub, zorder=5)

    # Arrow Pool -> Head
    ax.add_patch(FancyArrowPatch((10.22, 4.45), (10.74, 4.45),
                                 arrowstyle="-|>,head_length=6.5,head_width=4.0",
                                 color=arrow_c, linewidth=1.8, zorder=5))

    # 5. CLASSIFIER HEAD (x = 10.78 .. 12.96)
    ch = FancyBboxPatch((10.78, 2.95), 2.18, 2.95, boxstyle="round,pad=0.02,rounding_size=0.18",
                        facecolor=head_bg, edgecolor=head_edge, linewidth=2.0, zorder=2)
    ax.add_patch(ch)
    head_lines = [
        (5.45, "Linear 1024→128", True),
        (4.82, "BatchNorm · ReLU", False),
        (4.18, "Dropout 0.3", False),
        (3.55, "Linear 128→10", True),
    ]
    for hy, htxt, hbold in head_lines:
        ax.text(11.87, hy, htxt, ha="center", va="center", fontsize=12.8,
                fontweight="bold" if hbold else "medium",
                color=text_main if hbold else text_sub, zorder=5)

    # Arrow Head -> Output
    ax.add_patch(FancyArrowPatch((13.02, 4.45), (13.64, 4.45),
                                 arrowstyle="-|>,head_length=6.5,head_width=4.0",
                                 color=arrow_c, linewidth=1.8, zorder=5))

    # 6. OUTPUT BAR CHART (x = 13.70 .. 15.60)
    bar_heights = [0.36, 0.72, 0.42, 0.56, 0.38, 1.54, 0.54, 0.36]
    bx = 13.78
    bw = 0.14
    gap = 0.045
    ax.plot([13.68, 15.32], [3.62, 3.62], color=text_main, linewidth=1.4, zorder=4)
    for idx, bh in enumerate(bar_heights):
        is_hi = (idx == 5)
        b_rect = FancyBboxPatch((bx, 3.62), bw, bh, boxstyle="round,pad=0.0,rounding_size=0.02",
                                facecolor=bar_hi if is_hi else bar_base,
                                edgecolor=head_edge if is_hi else text_muted,
                                linewidth=0.9, zorder=4)
        ax.add_patch(b_rect)
        if is_hi:
            ax.text(bx + bw / 2, 3.62 + bh + 0.24, '"7"', ha="center", va="center",
                    fontsize=15.0, fontweight="bold", color=bar_hi, zorder=5)
        bx += bw + gap
    ax.text(14.50, 3.22, "class scores", ha="center", va="center", fontsize=12.5, color=text_sub)

    # NUMBERED STEP BADGES + LABELS
    steps = [
        (0.98, "1", "Input", badge_input, text_main),
        (3.57, "2", "Conv block 1", badge_conv, accent_1),
        (6.75, "3", "Conv block 2", badge_conv, accent_1),
        (9.35, "4", "Pool + flatten", badge_conv, accent_1),
        (11.87, "5", "Classifier head", badge_head, accent_2),
        (14.50, None, "Output", None, text_main),
    ]
    for sx, snum, slbl, bcol, tcol in steps:
        if snum is not None:
            circ = Circle((sx, 1.38), radius=0.22, facecolor=bcol, edgecolor="none", zorder=5)
            ax.add_patch(circ)
            ax.text(sx, 1.38, snum, ha="center", va="center", fontsize=13.0, fontweight="bold", color="#FFFFFF", zorder=6)
        ax.text(sx, 0.84, slbl, ha="center", va="center", fontsize=14.5, fontweight="bold", color=tcol, zorder=5)

    # FOOTNOTE CAPTION
    ax.text(
        8.0, 0.28,
        "Sizes shown for MNIST (151,754 parameters). CIFAR-100 and STL-10 use 4 conv blocks (64→512 filters) and a 512→256→K head.",
        ha="center", va="center", fontsize=12.2, style="italic", color=text_muted
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=220, facecolor=bg)
    plt.close(fig)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    thumbs = extract_thumbnails(REF_IMG)
    render_diagram("editorial", OUT_ED, thumbs)
    render_diagram("obsidian", OUT_OB, thumbs)
