"""Build the 15-slide QuantumSight PPTX (Dark Quantum Obsidian) — clean, box-free, high-visibility.

Design principles:
  - Minimalist open obsidian grid (accent bars & hairlines instead of nested bordered boxes)
  - High-visibility typography (14–16pt body/bullets, bold contrast lead-ins)
  - Slide 1 focused strictly on Project Title, Team Members & Roll Nos, Dept & University, Semester & Guide
  - Custom 3D Bloch sphere, Hilbert manifold, and 3D bar charts + Morph transitions & animations
"""
import os
import sys
import shutil
from PIL import Image

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from anim_engine import SlideAnimPlan, inject_transitions_and_animations
ASSETS = os.path.join(BASE_DIR, "assets")
PPTX_ASSETS = os.path.join(BASE_DIR, "pptx_assets")
OUT_PPTX = os.path.join(BASE_DIR, "QuantumSight_3D_Keynote.pptx")
BACKUP_PPTX = os.path.join(BASE_DIR, "QuantumSight_3D_Keynote_9slides_backup.pptx")

# Dark Quantum Obsidian Palette
C_BG = RGBColor(0x06, 0x0A, 0x17)
C_CARD_ALT = RGBColor(0x11, 0x18, 0x27)
C_BORDER = RGBColor(0x1E, 0x29, 0x3B)
C_CYAN = RGBColor(0x00, 0xE5, 0xFF)
C_CORAL = RGBColor(0xFF, 0x5A, 0x36)
C_VIOLET = RGBColor(0x8B, 0x5C, 0xF6)
C_EMERALD = RGBColor(0x10, 0xB9, 0x81)
C_AMBER = RGBColor(0xF5, 0x9E, 0x0B)
C_WHITE = RGBColor(0xF8, 0xFA, 0xFC)
C_LIGHT = RGBColor(0xCB, 0xD5, 0xE1)
C_MUTED = RGBColor(0x94, 0xA3, 0xB8)

FONT_HEAD = "Century Gothic"
FONT_BODY = "Inter"
FONT_MONO = "Ubuntu Sans Mono"


def asset(*parts) -> str:
    return os.path.join(ASSETS, *parts)


def p_asset(name: str) -> str:
    return os.path.join(PPTX_ASSETS, name)


def add_bg(slide):
    bg_path = p_asset("bg_carbon.png")
    if os.path.exists(bg_path):
        pic = slide.shapes.add_picture(bg_path, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
        pic.name = "!!bg_carbon"
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.045))
    bar.name = "!!top_accent"
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_CYAN
    bar.line.fill.background()


def add_rect(slide, x, y, w, h, fill=C_CARD_ALT, border=None, border_pt=0.9):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    return shp


def add_textbox(
    slide, x, y, w, h, text="", font=FONT_BODY, size=14, color=C_WHITE,
    bold=False, italic=False, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
    margin=0.03, name=None, line_spacing=1.18
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin * 0.5)
    tf.margin_bottom = Inches(margin * 0.5)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    return tb


def add_bullets(slide, x, y, w, h, items, font=FONT_BODY, size=14.0, color=C_LIGHT, space_after=10, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        if isinstance(item, tuple):
            prefix, body, pcol = item
            r1 = p.add_run()
            r1.text = prefix
            r1.font.name = font
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = pcol
            r2 = p.add_run()
            r2.text = body
            r2.font.name = font
            r2.font.size = Pt(size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = f"•  {item}"
            r.font.name = font
            r.font.size = Pt(size)
            r.font.color.rgb = color
    return tb


def add_image_fit(slide, img_path, x, y, max_w, max_h, name=None):
    if not os.path.exists(img_path):
        return None
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / max(ih, 1)
    box_ratio = max_w / max(max_h, 1e-6)
    if ratio >= box_ratio:
        w = max_w
        h = w / ratio
    else:
        h = max_h
        w = h * ratio
    cx = x + (max_w - w) / 2.0
    cy = y + (max_h - h) / 2.0
    pic = slide.shapes.add_picture(img_path, Inches(cx), Inches(cy), Inches(w), Inches(h))
    if name:
        pic.name = name
    return pic


def add_header(slide, slide_num, total_slides, section_tag, title):
    add_bg(slide)
    add_textbox(slide, 0.55, 0.14, 8.2, 0.26, section_tag.upper(), font=FONT_MONO, size=11.5, color=C_CYAN, bold=True, name="!!hdr_tag")
    add_textbox(slide, 0.55, 0.40, 12.1, 0.54, title, font=FONT_HEAD, size=25.5, color=C_WHITE, bold=True, name="!!hdr_title")
    line = add_rect(slide, 0.55, 0.98, 12.23, 0.015, fill=C_BORDER)
    line.name = "!!top_rule"
    add_textbox(slide, 11.45, 7.12, 1.33, 0.26, f"{slide_num:02d} / {total_slides:02d}", font=FONT_MONO, size=11.5, color=C_MUTED, align=PP_ALIGN.RIGHT)
    add_textbox(slide, 0.55, 7.12, 9.2, 0.26, "Hybrid Quantum-Classical Learning for Image Classification  •  QuantumSight", font=FONT_MONO, size=10.5, color=C_MUTED)
    return line


def add_open_section(slide, x, y, w, accent=C_CYAN, tag=None, title=None, title_size=18.5):
    bar = add_rect(slide, x, y, w, 0.05, fill=accent)
    cur_y = y + 0.10
    if tag:
        add_textbox(slide, x, cur_y, w, 0.25, tag.upper(), font=FONT_MONO, size=11.5, color=accent, bold=True)
        cur_y += 0.25
    if title:
        add_textbox(slide, x, cur_y, w, 0.42, title, font=FONT_HEAD, size=title_size, color=C_WHITE, bold=True)
        cur_y += 0.44
    return bar, cur_y


def build_slides(prs: Presentation):
    blank = prs.slide_layouts[6]
    TOTAL = 15
    anim_plans = []

    def emit(plan: SlideAnimPlan):
        anim_plans.append(plan)

    # -----------------------------------------------------------------------
    # SLIDE 1: Title and Team Introduction ONLY — Highlighted & Large
    # -----------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    add_bg(s1)
    orb1 = add_image_fit(s1, p_asset("quantum_orbit_ring.png"), 7.70, 0.70, 5.10, 5.10, name="!!orbit_ring")
    bloch1 = add_image_fit(s1, p_asset("bloch_3d.png"), 8.28, 1.28, 3.94, 3.94, name="!!bloch_sphere")

    t_title = add_textbox(s1, 0.65, 0.68, 7.10, 1.50, "Hybrid Quantum-Classical Learning\nfor Image Classification", font=FONT_HEAD, size=30, color=C_WHITE, bold=True, line_spacing=1.15)
    div1 = add_rect(s1, 0.65, 2.38, 6.80, 0.05, fill=C_CYAN)

    lb_t = add_textbox(s1, 0.65, 2.74, 6.80, 0.30, "PROJECT TEAM", font=FONT_MONO, size=12.0, color=C_CYAN, bold=True)
    members_ob = [
        ("01", "Kalyan Jyoti Mishra", 0.65, 3.16, C_CYAN),
        ("02", "Akash Kumar Panda", 4.18, 3.16, C_VIOLET),
        ("03", "Aditya Polai", 0.65, 4.18, C_EMERALD),
        ("04", "Prabhudatta Samal", 4.18, 4.18, C_CORAL),
    ]
    team_shapes_ob = [lb_t]
    for m_num, m_name, mx, my, m_col in members_ob:
        accent_m = add_rect(s1, mx, my, 0.45, 0.04, fill=m_col)
        num_tb = add_textbox(s1, mx, my + 0.08, 3.35, 0.24, m_num, font=FONT_MONO, size=10.5, color=m_col, bold=True)
        nm_tb = add_textbox(s1, mx, my + 0.32, 3.40, 0.46, m_name, font=FONT_HEAD, size=18.5, color=C_WHITE, bold=True)
        team_shapes_ob.extend([accent_m, num_tb, nm_tb])

    lb_g = add_textbox(s1, 0.65, 5.45, 6.80, 0.30, "FACULTY GUIDE", font=FONT_MONO, size=12.0, color=C_EMERALD, bold=True)
    val_g = add_textbox(
        s1, 0.65, 5.80, 7.00, 0.65,
        "Prof. Debasish Bhowmick",
        font=FONT_HEAD, size=22.0, color=C_WHITE, bold=True
    )

    add_textbox(s1, 11.70, 7.14, 1.08, 0.24, "01 / 15", font=FONT_MONO, size=9.5, color=C_MUTED, align=PP_ALIGN.RIGHT)
    emit(
        SlideAnimPlan("fade")
        .add([t_title], "slide_left", start=50)
        .add([div1], "wipe_r", start=120)
        .add(team_shapes_ob, "slide_up", start=180, step=45)
        .add([lb_g, val_g], "slide_left", start=380, step=60)
        .add([orb1, bloch1], "fade_only", start=120, step=50)
        .add_rot(orb1)
        .add_pulse(bloch1)
    )

    # -----------------------------------------------------------------------
    # SLIDE 2: Introduction – What Are We Studying? (Open 4-Quadrant Grid)
    # -----------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header(s2, 2, TOTAL, "01 / Introduction & Motivation", "Introduction — What Are We Studying?")

    quads2 = [
        (0.55, 1.42, C_CORAL, "01 / TASK", "Image Classification", "Assigns input images to C categories based on spatial and visual patterns."),
        (6.85, 1.42, C_CORAL, "02 / BASELINE", "Classical CNN", "Conv filters, BatchNorm, ReLU & pooling layers extract hierarchical features."),
        (0.55, 4.24, C_VIOLET, "03 / PARADIGM", "Quantum Machine Learning", "Qubit superposition, entanglement & trainable gates process encoded features."),
        (6.85, 4.24, C_CYAN, "04 / HYBRID", "Hybrid CNN-VQC", "Combines a classical CNN trunk with a variational quantum circuit head."),
    ]
    left2, right2 = [], []
    for idx, (qx, qy, qcol, qtg, qttl, qdesc) in enumerate(quads2):
        bar, cy = add_open_section(s2, qx, qy, 5.90, accent=qcol, tag=qtg, title=qttl, title_size=22.5)
        tb = add_textbox(s2, qx, cy + 0.14, 5.90, 1.65, qdesc, font=FONT_BODY, size=20.0, color=C_LIGHT, line_spacing=1.28)
        if idx % 2 == 0:
            left2.extend([bar, tb])
        else:
            right2.extend([bar, tb])

    emit(
        SlideAnimPlan("push_r")
        .add(left2, "slide_left", start=80, step=80)
        .add(right2, "slide_right", start=120, step=80)
    )

    # -----------------------------------------------------------------------
    # SLIDE 3: Problem Statement and Literature Review
    # -----------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header(s3, 3, TOTAL, "02 / Problem & Prior Work", "Problem Statement and Literature Review")

    bar3_l, y3_l = add_open_section(s3, 0.55, 1.20, 5.10, accent=C_CORAL, tag="PART A", title="Problem Statement", title_size=19.5)
    bar3_l.name = "!!bar_l"
    b3_l = add_bullets(s3, 0.55, y3_l + 0.14, 5.10, 4.75, [
        ("CNN Limits:  ", "Accuracy & robustness drop on complex or perturbed images.", C_CORAL),
        ("Trade-offs:  ", "Compute cost & scaling need multi-dataset study.", C_AMBER),
        ("Goal:  ", "Test if PQC layers add measurable gains.", C_CYAN),
    ], size=18.0, space_after=18, line_spacing=1.22)

    bar3_r, y3_r = add_open_section(s3, 6.00, 1.20, 6.78, accent=C_CYAN, tag="PART B  •  BASE PAPER LITERATURE", title="Prior Research Directions", title_size=19.5)
    bar3_r.name = "!!bar_r"
    lit = [
        ("1. Havlíček et al.", "Quantum Kernels", "Synthetic", "+8%", "Limit: Low-dim synthetic data", C_CYAN),
        ("2. Schuld et al.", "Quantum Circuits", "MNIST", "+5%", "Limit: Ideal simulator, digits", C_VIOLET),
        ("3. Cong et al.", "Quantum CNNs", "CIFAR-10", "+3%", "Limit: Shallow depth & sim cost", C_EMERALD),
    ]
    right3_items, right3_badges = [], []
    ry = y3_r + 0.12
    for auth, app, ds, gain, lim, acol in lit:
        t1 = add_textbox(s3, 6.00, ry, 3.35, 0.36, auth, font=FONT_HEAD, size=18.5, color=acol, bold=True)
        t_ds = add_textbox(s3, 9.45, ry, 1.60, 0.36, ds, font=FONT_MONO, size=13.0, color=C_LIGHT, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        b_gn = add_rect(s3, 11.18, ry, 1.60, 0.36, fill=acol)
        t_gn = add_textbox(s3, 11.18, ry, 1.60, 0.36, gain, font=FONT_MONO, size=14.0, color=C_BG, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        t2 = add_textbox(s3, 6.00, ry + 0.42, 6.78, 0.46, f"{app}  •  {lim}", font=FONT_BODY, size=16.0, color=C_LIGHT)
        right3_items.extend([t1, t_ds, t2])
        right3_badges.extend([b_gn, t_gn])
        ry += 1.20

    nt3 = add_textbox(s3, 6.00, 6.05, 6.78, 0.70, "Note: Literature gains above are cited from Shahzad (arXiv:2509.13353) — not our experimental outputs.", font=FONT_BODY, size=13.5, color=C_AMBER, italic=True, bold=True)
    emit(
        SlideAnimPlan("cover_l")
        .add([bar3_l], "wipe_r", start=50)
        .add([b3_l], "slide_left", start=120)
        .add([bar3_r], "wipe_r", start=140)
        .add(right3_items, "slide_right", start=190, step=55)
        .add(right3_badges, "zoom_pop", start=260, step=65)
        .add([nt3], "fade_only", start=420)
    )

    # -----------------------------------------------------------------------
    # SLIDE 4: Research Gaps and Proposed Objectives (Morphs !!bar_l / !!bar_r from Slide 3)
    # -----------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header(s4, 4, TOTAL, "02 / Gaps & Objectives", "Research Gaps and Proposed Objectives")

    bar4_l, y4_l = add_open_section(s4, 0.55, 1.20, 4.45, accent=C_CORAL, tag="IDENTIFIED GAPS", title="Research Gaps", title_size=19.5)
    bar4_l.name = "!!bar_l"
    b4_l = add_bullets(s4, 0.55, y4_l + 0.10, 4.45, 4.80, [
        ("Complexity Gap:  ", "Few hybrid vs. CNN studies across varied datasets.", C_CORAL),
        ("Resource Gap:  ", "Missing time, CPU & RAM profiling.", C_AMBER),
        ("Security Gap:  ", "Incomplete PGD robustness evaluation.", C_CORAL),
    ], size=17.2, space_after=15, line_spacing=1.20)

    orb4 = add_image_fit(s4, p_asset("quantum_orbit_ring.png"), 5.55, 1.24, 2.24, 2.24, name="!!orbit_ring")
    bloch4 = add_image_fit(s4, p_asset("bloch_3d.png"), 5.82, 1.51, 1.70, 1.70, name="!!bloch_sphere")
    man4 = add_image_fit(s4, p_asset("hilbert_manifold_3d.png"), 5.08, 3.56, 3.18, 2.50, name="!!hilbert_3d")
    cap4 = add_textbox(s4, 5.04, 6.14, 3.26, 0.45, "HILBERT MANIFOLD VS. HYPERPLANE", font=FONT_MONO, size=11.5, color=C_CYAN, align=PP_ALIGN.CENTER, bold=True)

    bar4_r, y4_r = add_open_section(s4, 8.33, 1.20, 4.45, accent=C_CYAN, tag="STUDY GOALS", title="Proposed Objectives", title_size=19.5)
    bar4_r.name = "!!bar_r"
    b4_r = add_bullets(s4, 8.33, y4_r + 0.10, 4.45, 4.80, [
        ("Compare Models:  ", "Hybrid VQC vs. Classical CNN.", C_CYAN),
        ("3 Benchmarks:  ", "MNIST, CIFAR-100 & STL-10.", C_EMERALD),
        ("Telemetry:  ", "Profile time, CPU & memory.", C_VIOLET),
        ("Robustness:  ", "Test PGD attacks (ε = 0.1).", C_CYAN),
    ], size=17.2, space_after=13, line_spacing=1.20)
    emit(
        SlideAnimPlan("morph")
        .add([b4_l], "slide_left", start=120)
        .add([b4_r], "slide_right", start=160)
        .add([man4], "zoom_pop", start=200)
        .add([cap4, orb4, bloch4], "fade_only", start=220, step=40)
        .add_rot(orb4)
        .add_pulse(bloch4)
    )

    # -----------------------------------------------------------------------
    # SLIDE 5: Dataset Overview
    # -----------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header(s5, 5, TOTAL, "03 / Methodology & Data", "Dataset Overview — Three Complexity Tiers")

    ds_rows = [
        (1.18, C_CYAN, "MNIST", ["28 × 28 Grayscale (1 ch)", "10 digit classes", "Simple baseline"], asset("mnist_4q", "sample_images_training_samples.png")),
        (3.12, C_AMBER, "CIFAR-100", ["32 × 32 RGB (3 ch)", "100 fine-grained classes", "High-difficulty task"], asset("cifar100_4q", "sample_images_training_samples.png")),
        (5.06, C_EMERALD, "STL-10", ["96 × 96 RGB (3 ch)", "10 natural classes", "Complex visual textures"], asset("stl10_4q", "sample_images_training_samples.png")),
    ]
    bars5, txt5, imgs5 = [], [], []
    for idx, (y, col, ttl, bullets, img_p) in enumerate(ds_rows):
        bar = add_rect(s5, 0.55, y, 0.08, 1.66, fill=col)
        t = add_textbox(s5, 0.78, y + 0.00, 4.10, 0.42, ttl, font=FONT_HEAD, size=20.5, color=col, bold=True)
        bl = add_bullets(s5, 0.78, y + 0.46, 4.15, 1.22, bullets, size=16.0, space_after=4, line_spacing=1.14)
        im = add_image_fit(s5, img_p, 5.00, y + 0.06, 7.78, 1.54)
        bars5.append(bar)
        txt5.extend([t, bl])
        imgs5.append(im)
    emit(
        SlideAnimPlan("wipe_r")
        .add(bars5, "wipe_down", start=60, step=110)
        .add(txt5, "slide_left", start=100, step=70)
        .add(imgs5, "zoom_pop", start=160, step=120)
    )

    # -----------------------------------------------------------------------
    # SLIDE 6: Overall Proposed Methodology
    # -----------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header(s6, 6, TOTAL, "03 / Proposed Methodology", "Overall Proposed Methodology")

    pipe_line = add_rect(s6, 1.15, 1.96, 11.00, 0.045, fill=C_CYAN)
    stages6 = [
        ("01", "Input Images", "MNIST 28×28\nCIFAR 32×32\nSTL-10 96×96", C_LIGHT),
        ("02", "Preprocessing", "Resize & Crop\nNormalize\n80/20 Split", C_LIGHT),
        ("03", "CNN Trunk", "Conv2d + BN\nReLU + Pool\nAdaptivePool", C_CORAL),
        ("04", "Reduction", "Linear → ReLU\n16 amplitudes\nor n angles", C_AMBER),
        ("05", "Processing", "Classical FC\nOR 4-Qubit\nVQC Layer", C_CYAN),
        ("06", "Output", "Linear Logits\nCross-Entropy\nPrediction", C_EMERALD),
    ]
    badges6, labels6 = [], []
    sx = 0.55
    for num, sttl, sdesc, scol in stages6:
        badge = add_rect(s6, sx + 0.58, 1.58, 0.72, 0.68, fill=C_CARD_ALT, border=None)
        btxt = add_textbox(s6, sx + 0.58, 1.58, 0.72, 0.68, num, font=FONT_MONO, size=17.0, color=scol, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        tt = add_textbox(s6, sx, 2.44, 1.92, 0.42, sttl, font=FONT_HEAD, size=16.2, color=scol, bold=True, align=PP_ALIGN.CENTER)
        td = add_textbox(s6, sx, 2.92, 1.92, 1.32, sdesc, font=FONT_BODY, size=14.5, color=C_LIGHT, align=PP_ALIGN.CENTER, line_spacing=1.20)
        badges6.extend([badge, btxt])
        labels6.extend([tt, td])
        sx += 2.07

    bar6_a, y6_a = add_open_section(s6, 0.55, 4.72, 5.80, accent=C_CORAL, tag="TRACK A  •  BASELINE", title="Classical CNN", title_size=19.5)
    bar6_a.name = "!!track_rule"
    b6_a = add_bullets(s6, 0.55, y6_a + 0.06, 5.80, 1.50, [
        "Deeper CNN trunk (up to 512 channels).",
        "Global pooling → Linear + BN + Dropout head.",
    ], size=16.8, space_after=6)

    bar6_b, y6_b = add_open_section(s6, 6.95, 4.72, 5.80, accent=C_CYAN, tag="TRACK B  •  PROPOSED", title="Hybrid Quantum-Classical", title_size=19.5)
    b6_b = add_bullets(s6, 6.95, y6_b + 0.06, 5.80, 1.50, [
        "Compact CNN + Reducer feeds 4q / 2q circuit.",
        "Trainable BasicEntanglerLayers → output head.",
    ], size=16.8, space_after=6)
    emit(
        SlideAnimPlan("push_r")
        .add([pipe_line], "wipe_r", start=50)
        .add(badges6, "zoom_pop", start=90, step=45)
        .add(labels6, "slide_up", start=130, step=45)
        .add([bar6_a, b6_a], "slide_left", start=340, step=60)
        .add([bar6_b, b6_b], "slide_right", start=360, step=60)
    )

    # -----------------------------------------------------------------------
    # SLIDE 7: Classical CNN Architecture (Morphs Track A !!track_rule from Slide 6)
    # -----------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header(s7, 7, TOTAL, "03 / Classical Baseline", "Classical CNN Architecture (Baseline)")

    track_rule7 = add_rect(s7, 0.55, 1.14, 12.23, 0.045, fill=C_CORAL)
    track_rule7.name = "!!track_rule"
    im7 = add_image_fit(s7, p_asset("cnn_arch_obsidian.png"), 0.55, 1.24, 12.23, 5.58)
    emit(SlideAnimPlan("morph").add([im7], "zoom_pop", start=140))

    # -----------------------------------------------------------------------
    # SLIDE 8: Introduction to the Quantum Computing Component
    # -----------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header(s8, 8, TOTAL, "03 / Quantum Foundations", "Introduction to the Quantum Component")

    q_concepts = [
        (0.55, 1.20, C_CYAN, "01 / UNIT", "Qubits", "Superposition of |0⟩ and |1⟩ simultaneously."),
        (4.65, 1.20, C_VIOLET, "02 / OPERATIONS", "Quantum Gates", "Rotations & CNOT ops transform states."),
        (8.75, 1.20, C_EMERALD, "03 / LEARNING", "Parameterized Gates", "Trainable angles updated via backprop."),
        (0.55, 3.26, C_AMBER, "04 / CORRELATION", "Entanglement", "Links qubits via BasicEntanglerLayers."),
        (4.65, 3.26, C_CORAL, "05 / OUTPUT", "Measurement", "Pauli-Z expectation → classical values."),
    ]
    q_left, q_mid, q_right = [], [], []
    for idx, (cx, cy, col, tg, ttl, desc) in enumerate(q_concepts):
        b, n_y = add_open_section(s8, cx, cy, 3.92, accent=col, tag=tg, title=ttl, title_size=19.0)
        td = add_textbox(s8, cx, n_y + 0.06, 3.92, 1.00, desc, font=FONT_BODY, size=16.8, color=C_LIGHT, line_spacing=1.18)
        if idx in (0, 3):
            q_left.extend([b, td])
        elif idx in (1, 4):
            q_mid.extend([b, td])
        else:
            q_right.extend([b, td])

    orb8 = add_image_fit(s8, p_asset("quantum_orbit_ring.png"), 9.38, 3.35, 2.75, 2.75, name="!!orbit_ring")
    bloch8 = add_image_fit(s8, p_asset("bloch_3d.png"), 9.76, 3.73, 1.98, 1.98, name="!!bloch_sphere")

    role_bar8 = add_rect(s8, 0.55, 5.42, 8.10, 0.05, fill=C_CYAN)
    role_bar8.name = "!!q_bar"
    role_bg = add_rect(s8, 0.55, 5.48, 8.10, 1.38, fill=C_CARD_ALT, border=None)
    role_t = add_textbox(
        s8, 0.78, 5.56, 7.64, 1.22,
        "4-Qubit Role:  Encodes 16 CNN features into 2⁴ = 16 states across 2 entangled layers, outputting 4 Pauli-Z values.",
        font=FONT_BODY, size=17.0, color=C_WHITE, bold=True, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.18
    )
    emit(
        SlideAnimPlan("cover_l")
        .add(q_left, "slide_left", start=60, step=80)
        .add(q_mid, "slide_up", start=120, step=80)
        .add(q_right, "slide_right", start=180, step=60)
        .add([role_bar8], "wipe_r", start=280)
        .add([role_bg, role_t], "slide_up", start=310, step=40)
        .add([orb8, bloch8], "fade_only", start=150, step=50)
        .add_rot(orb8)
        .add_pulse(bloch8)
    )

    # -----------------------------------------------------------------------
    # SLIDE 9: Complete Hybrid Quantum-Classical Architecture (Morphs !!q_bar from Slide 8)
    # -----------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header(s9, 9, TOTAL, "03 / Hybrid Architecture", "Complete Hybrid Quantum-Classical Architecture")

    bar9_l, y9_l = add_open_section(s9, 0.55, 1.20, 6.20, accent=C_CYAN, tag="7-STEP HYBRID PIPELINE", title="Signal Flow", title_size=19.5)
    bar9_l.name = "!!q_bar"
    steps9 = [
        ("1. Input Image:  ", "Enters classical CNN trunk.", C_LIGHT),
        ("2. CNN Features:  ", "Conv + BN + ReLU + Pool + AdaptivePool.", C_CORAL),
        ("3. Reduction:  ", "Linear → ReLU → 16 amplitudes / n angles.", C_AMBER),
        ("4. Encoding:  ", "Amplitude or Angle Embedding on 4q / 2q.", C_CYAN),
        ("5. VQC Layer:  ", "2 trainable BasicEntanglerLayers.", C_VIOLET),
        ("6. Readout:  ", "Pauli-Z expectation values → FC head.", C_EMERALD),
        ("7. Prediction:  ", "Linear(n→128) → Dropout → C logits.", C_CYAN),
    ]
    b9_l = add_bullets(s9, 0.55, y9_l + 0.06, 6.20, 4.85, steps9, size=16.6, space_after=10, line_spacing=1.16)

    t9_1 = add_textbox(s9, 7.05, 1.22, 5.70, 0.34, "4-Qubit Amplitude VQC (MNIST / CIFAR / STL-10)", font=FONT_MONO, size=12.5, color=C_VIOLET, bold=True)
    im9_1 = add_image_fit(s9, asset("stl10_4q", "quantum_circuit.png"), 7.05, 1.60, 5.70, 2.30)
    t9_2 = add_textbox(s9, 7.05, 4.08, 5.70, 0.34, "2-Qubit Angle VQC (MNIST Ablation)", font=FONT_MONO, size=12.5, color=C_EMERALD, bold=True)
    im9_2 = add_image_fit(s9, asset("mnist_2q_angle", "quantum_circuit.png"), 7.05, 4.46, 5.70, 2.30)
    emit(
        SlideAnimPlan("morph")
        .add([b9_l], "slide_left", start=120)
        .add([t9_1, t9_2], "slide_right", start=180, step=100)
        .add([im9_1, im9_2], "zoom_pop", start=220, step=140)
    )

    # -----------------------------------------------------------------------
    # SLIDE 10: Experimental Setup
    # -----------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_header(s10, 10, TOTAL, "03 / Experimental Setup", "Experimental Setup & Team Environment")

    bar10_l, y10_l = add_open_section(s10, 0.55, 1.20, 5.85, accent=C_CYAN, tag="BENCHMARK PROTOCOL", title="Paper & Evaluation Setup", title_size=19.5)
    b10_l = add_bullets(s10, 0.55, y10_l + 0.14, 5.85, 4.80, [
        ("Datasets:  ", "MNIST (10), CIFAR-100 (100), STL-10 (10).", C_CYAN),
        ("Splits:  ", "80/20 train-val + official test splits.", C_CORAL),
        ("Training:  ", "50 epochs (4q), batch 64, Label Smooth 0.1.", C_EMERALD),
        ("Optimizers:  ", "Hybrid: AdamW+OneCycle | CNN: Adam+Cosine.", C_VIOLET),
        ("PGD & Logs:  ", "Time, CPU, RAM (psutil); PGD ε = 0.1.", C_AMBER),
    ], size=17.4, space_after=15, line_spacing=1.20)

    bar10_r, y10_r = add_open_section(s10, 6.92, 1.20, 5.85, accent=C_EMERALD, tag="TEAM IMPLEMENTATION", title="QuantumSight Environment", title_size=19.5)
    bar10_r.name = "!!bar_r"
    b10_r = add_bullets(s10, 6.92, y10_r + 0.14, 5.85, 4.80, [
        ("Stack:  ", "Python 3.10 • PyTorch 2.5.1 CUDA • PennyLane 0.42.", C_CYAN),
        ("Simulator:  ", "PennyLane default.qubit statevector.", C_VIOLET),
        ("Code Fixes:  ", "Modular src/, batch-norm fix, safe eval, ablations.py.", C_EMERALD),
        ("Runs Done:  ", "4 configs (4q @ 50 ep; 2q @ 10 ep) + 3-seed ablation.", C_AMBER),
    ], size=17.4, space_after=15, line_spacing=1.20)
    emit(
        SlideAnimPlan("push_r")
        .add([bar10_l], "wipe_r", start=50)
        .add([b10_l], "slide_left", start=110)
        .add([bar10_r], "wipe_r", start=160)
        .add([b10_r], "slide_right", start=200)
    )

    # -----------------------------------------------------------------------
    # SLIDE 11: Accuracy Comparison (Morphs !!bar_r from Slide 10)
    # -----------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_header(s11, 11, TOTAL, "04 / Results & Analysis", "Accuracy Comparison — Does Hybrid Perform Better?")

    im11 = add_image_fit(s11, p_asset("paper_vs_ours_bars.png"), 0.55, 1.28, 6.75, 5.45)

    bar11_r, y11_r = add_open_section(s11, 7.50, 1.28, 5.28, accent=C_EMERALD, tag="EXACT METRICS", title="Paper vs. Our Test Runs", title_size=20.5)
    bar11_r.name = "!!bar_r"
    rows11 = [
        ("Dataset", "Paper (H / C)", "Our Test (H / C)", "Our Δ", C_MUTED, True),
        ("MNIST 4q", "99.38 / 98.21%", "99.55 / 98.26%", "+1.29%", C_CYAN, False),
        ("CIFAR-100", "41.69 / 32.25%", "45.54 / 33.34%", "+12.20%", C_AMBER, False),
        ("STL-10 4q", "74.05 / 63.76%", "74.44 / 58.95%", "+15.49%", C_EMERALD, False),
        ("MNIST 2q*", "— (ablation)", "96.32 / 98.50%", "-2.18%", C_VIOLET, False),
    ]
    rows_anim = []
    ty = y11_r + 0.14
    for idx, (ds_l, p_l, o_l, d_l, rcol, is_hdr) in enumerate(rows11):
        row_bg = C_CARD_ALT if (is_hdr or idx % 2 == 0) else RGBColor(0x0B, 0x0F, 0x1B)
        rc = add_rect(s11, 7.50, ty, 5.28, 0.78, fill=row_bg, border=None)
        c1 = add_textbox(s11, 7.56, ty + 0.20, 1.18, 0.38, ds_l, font=FONT_MONO, size=12.4, color=rcol, bold=True)
        c2 = add_textbox(s11, 8.74, ty + 0.20, 1.54, 0.38, p_l, font=FONT_MONO, size=11.4, color=C_LIGHT, bold=is_hdr)
        c3 = add_textbox(s11, 10.28, ty + 0.20, 1.60, 0.38, o_l, font=FONT_MONO, size=11.4, color=C_WHITE, bold=True)
        c4 = add_textbox(s11, 11.88, ty + 0.20, 0.86, 0.38, d_l, font=FONT_MONO, size=12.2, color=rcol, bold=True, align=PP_ALIGN.RIGHT)
        rows_anim.extend([rc, c1, c2, c3, c4])
        ty += 0.88

    emit(
        SlideAnimPlan("morph")
        .add([im11], "zoom_pop", start=100)
        .add(rows_anim, "slide_right", start=160, step=30)
    )

    # -----------------------------------------------------------------------
    # SLIDE 12: Training Performance and Computational Analysis
    # -----------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_header(s12, 12, TOTAL, "04 / Dynamics & Compute", "Training Performance and Computational Analysis")

    plots12 = [
        (0.55, 1.18, 4.00, 2.75, C_CYAN, "Loss Curves (Train vs. Val)", asset("stl10_4q", "training_curves_loss.png")),
        (4.67, 1.18, 4.00, 2.75, C_EMERALD, "Validation Accuracy Curves", asset("stl10_4q", "training_curves_accuracy.png")),
        (8.79, 1.18, 3.99, 2.75, C_AMBER, "Epoch Training Time (s)", asset("stl10_4q", "resource_time.png")),
        (0.55, 4.10, 4.00, 2.75, C_VIOLET, "Memory Consumption (GB)", asset("stl10_4q", "resource_memory.png")),
        (4.67, 4.10, 4.00, 2.75, C_CORAL, "CPU Utilization (%)", asset("stl10_4q", "resource_cpu.png")),
    ]
    bars12, ttl12, imgs12 = [], [], []
    for px, py, pw, ph, pcol, pttl, ppath in plots12:
        bar = add_rect(s12, px, py, pw, 0.045, fill=pcol)
        tt = add_textbox(s12, px, py + 0.06, pw, 0.30, pttl, font=FONT_MONO, size=12.5, color=pcol, bold=True)
        im = add_image_fit(s12, ppath, px, py + 0.38, pw, ph - 0.40)
        bars12.append(bar)
        ttl12.append(tt)
        imgs12.append(im)

    bar12_a, y12_a = add_open_section(s12, 8.85, 4.10, 3.92, accent=C_CYAN, tag="KEY FINDINGS", title="Dynamics & Runtime", title_size=17.5)
    b12_a = add_bullets(s12, 8.85, y12_a + 0.04, 3.92, 2.00, [
        ("Convergence:  ", "Hybrid ~74% val vs ~53–64% CNN.", C_CYAN),
        ("Loss Scale:  ", "Train per-batch; Val per-sample.", C_AMBER),
        ("Timing:  ", "Simulated runtime — no speedup claimed.", C_LIGHT),
    ], size=14.8, space_after=6, line_spacing=1.14)
    emit(
        SlideAnimPlan("push_u")
        .add(bars12, "wipe_r", start=50, step=60)
        .add(ttl12, "fade_only", start=90, step=60)
        .add(imgs12, "zoom_pop", start=120, step=70)
        .add([bar12_a, b12_a], "slide_right", start=320, step=70)
    )

    # -----------------------------------------------------------------------
    # SLIDE 13: Model Prediction and Feature-Space Analysis
    # -----------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_header(s13, 13, TOTAL, "04 / Predictions & Geometry", "Model Prediction and Feature-Space Analysis")

    quad13 = [
        (0.55, 1.22, 2.95, 3.30, C_CYAN, "Confusion Matrix (Hybrid)", asset("mnist_4q", "confusion_matrix_Hybrid.png")),
        (3.64, 1.22, 2.95, 3.30, C_CORAL, "Confusion Matrix (Classical)", asset("mnist_4q", "confusion_matrix_Classical.png")),
        (6.73, 1.22, 2.95, 3.30, C_VIOLET, "PCA Space (Hybrid)", asset("mnist_4q", "feature_space_pca_Hybrid.png")),
        (9.82, 1.22, 2.96, 3.30, C_EMERALD, "t-SNE Space (Hybrid)", asset("mnist_4q", "feature_space_tsne_Hybrid.png")),
    ]
    bars13, ttl13, imgs13 = [], [], []
    for px, py, pw, ph, pcol, pttl, ppath in quad13:
        bar = add_rect(s13, px, py, pw, 0.045, fill=pcol)
        tt = add_textbox(s13, px, py + 0.06, pw, 0.30, pttl, font=FONT_MONO, size=12.2, color=pcol, bold=True)
        im = add_image_fit(s13, ppath, px, py + 0.38, pw, ph - 0.40)
        bars13.append(bar)
        ttl13.append(tt)
        imgs13.append(im)

    pt1 = add_textbox(s13, 0.55, 4.74, 2.40, 0.94, "STL-10 Hybrid\nPredictions", font=FONT_MONO, size=14.5, color=C_CYAN, bold=True, valign=MSO_ANCHOR.MIDDLE)
    im1 = add_image_fit(s13, asset("stl10_4q", "predictions_Hybrid.png"), 3.02, 4.68, 9.76, 1.04)
    pt2 = add_textbox(s13, 0.55, 5.86, 2.40, 0.94, "STL-10 Classical\nPredictions", font=FONT_MONO, size=14.5, color=C_CORAL, bold=True, valign=MSO_ANCHOR.MIDDLE)
    im2 = add_image_fit(s13, asset("stl10_4q", "predictions_Classical.png"), 3.02, 5.80, 9.76, 1.04)

    emit(
        SlideAnimPlan("wipe_r")
        .add(bars13, "wipe_r", start=50, step=55)
        .add(ttl13, "fade_only", start=80, step=55)
        .add(imgs13, "zoom_pop", start=120, step=70)
        .add([pt1, im1], "slide_left", start=320, step=60)
        .add([pt2, im2], "slide_right", start=380, step=60)
    )

    # -----------------------------------------------------------------------
    # SLIDE 14: Limitations & MNIST Ablation (Links !!bar_l/!!bar_r to Slide 15)
    # -----------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_header(s14, 14, TOTAL, "05 / Limitations & Ablations", "Limitations and MNIST Ablation")

    bar14_l, y14_l = add_open_section(s14, 0.55, 1.32, 5.75, accent=C_EMERALD, tag="CONSTRAINTS", title="Current Limitations", title_size=21.5)
    bar14_l.name = "!!bar_l"
    b14_l = add_bullets(s14, 0.55, y14_l + 0.18, 5.75, 4.80, [
        ("2–4 Qubits:  ", "Exponential O(2ⁿ) simulation cost.", C_CORAL),
        ("Shallow VQC:  ", "2-layer BasicEntanglerLayers only.", C_AMBER),
        ("Simulator Only:  ", "Not tested on real quantum hardware.", C_CORAL),
        ("PGD Fragility:  ", "Weak robustness on complex RGB data.", C_AMBER),
    ], size=18.5, space_after=20, line_spacing=1.24)

    bar14_m, y14_m = add_open_section(s14, 6.72, 1.32, 6.06, accent=C_VIOLET, tag="3-SEED ABLATION", title="MNIST Sweep", title_size=21.5)
    bar14_m.name = "!!bar_r"
    im14 = add_image_fit(s14, p_asset("ablation_3d_bars.png"), 6.72, y14_m + 0.12, 6.06, 2.90)
    b14_m = add_bullets(s14, 6.72, y14_m + 3.12, 6.06, 1.80, [
        ("Qubits:  ", "2q→4q gains +0.86%.", C_CYAN),
        ("Depth:  ", "2L optimal (99.34%).", C_VIOLET),
        ("Angle:  ", "48.6% fewer params.", C_EMERALD),
    ], size=17.0, space_after=8, line_spacing=1.18)

    emit(
        SlideAnimPlan("push_r")
        .add([bar14_l], "wipe_r", start=50)
        .add([b14_l], "slide_left", start=100)
        .add([bar14_m], "wipe_r", start=150)
        .add([im14], "zoom_pop", start=190)
        .add([b14_m], "slide_up", start=260)
    )

    # -----------------------------------------------------------------------
    # SLIDE 15: Conclusion and References (Morphs !!bar_l / !!bar_r / !!col_div2 from Slide 14)
    # -----------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_header(s15, 15, TOTAL, "05 / Conclusion & Citations", "Conclusion and References")

    bar15_l, y15_l = add_open_section(s15, 0.55, 1.38, 5.85, accent=C_EMERALD, tag="FINAL TAKEAWAYS", title="Key Conclusions", title_size=21.5)
    bar15_l.name = "!!bar_l"
    b15_l = add_bullets(s15, 0.55, y15_l + 0.18, 5.85, 4.80, [
        ("Viable Approach:  ", "Hybrid CNN + VQC works across 3 vision tiers.", C_EMERALD),
        ("Test Gains:  ", "+1.29% MNIST • +12.20% CIFAR-100 • +15.49% STL-10.", C_CYAN),
        ("Honest Scope:  ", "Simulated classically — no quantum speedup claimed.", C_AMBER),
        ("Next Step:  ", "Real NISQ hardware & adversarial hardening.", C_VIOLET),
    ], size=18.5, space_after=20, line_spacing=1.24)

    bar15_r, y15_r = add_open_section(s15, 6.82, 1.38, 5.96, accent=C_VIOLET, tag="CITATIONS & REPOS", title="Major References", title_size=21.5)
    bar15_r.name = "!!bar_r"
    b15_r = add_bullets(s15, 6.82, y15_r + 0.18, 5.96, 4.80, [
        ("Base Paper:  ", "Shahzad, arXiv:2509.13353 (2025).", C_CYAN),
        ("Literature:  ", "Havlíček et al. • Schuld et al. • Cong et al.", C_VIOLET),
        ("Stack:  ", "PyTorch 2.5.1 • PennyLane 0.42.3 • torchattacks.", C_LIGHT),
        ("Repos:  ", "adnanphp/Hybrid-Quantum-Classical\n             Taste-d-Thunder/Quantumsight", C_EMERALD),
    ], size=18.0, space_after=20, line_spacing=1.24)

    emit(
        SlideAnimPlan("morph")
        .add([b15_l], "slide_left", start=120)
        .add([b15_r], "slide_right", start=160)
    )

    return anim_plans


def main():
    if os.path.exists(OUT_PPTX) and not os.path.exists(BACKUP_PPTX):
        shutil.copy2(OUT_PPTX, BACKUP_PPTX)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    anim_plans = build_slides(prs)
    prs.save(OUT_PPTX)
    inject_transitions_and_animations(OUT_PPTX, anim_plans)
    print(f"Generated box-free 15-slide Dark Keynote PPTX -> {OUT_PPTX}")


if __name__ == "__main__":
    main()
