"""
Yoga Pose Card Deck Generator
=============================

Generates a print-ready PDF deck of yoga pose cards with:
- Anatomical illustrations with color-coded muscles
- Bilingual names (Sanskrit, German, English)
- Step-by-step instructions and contraindications
- Directory cards with thumbnails
- Grouped directory by category
- Automatic versioning with build numbers

Usage:
    python3 create_yoga_cards.py

Output:
    output/Yoga_Posen_Starter_Set_<version>.<build>.pdf

Configuration:
    theme.json      - Colors, fonts, version
    layout.json     - Card dimensions
    buildnumber.txt - Auto-incrementing build number
    poses/*.json    - Pose metadata
    images/*.jpg    - Pose illustrations
"""

#!/usr/bin/env python3
"""
Yoga Posen Starter-Set – Print-ready Card Deck
Optimierte Version: klare Struktur, Theme/Layout/Sprache getrennt.
"""

import json
import platform
import requests
from pathlib import Path

from reportlab.lib.units import mm as MM
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
OUTPUT = BASE_DIR / "Yoga_Posen_Starter_Set.pdf"
IMG_DIR = BASE_DIR / "images"
POSES_DIR = BASE_DIR / "poses"
THEME_FILE = BASE_DIR / "theme.json"
LAYOUT_FILE = BASE_DIR / "layout.json"
LANG_DIR = BASE_DIR / "languages"
LANGUAGE = "de"  # "de" or "en"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def translate_text(text: str, target: str = "en", source: str = "de") -> str:
    if not text or not isinstance(text, str):
        return text or ""
    try:
        r = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text},
            timeout=5,
        )
        if r.status_code == 200:
            return "".join(part[0] for part in r.json()[0] if part[0])
    except Exception:
        pass
    return text

def translate_list(items, target="en", source="de"):
    return [translate_text(item, target, source) for item in (items or [])]

def register_fonts(theme: dict):
    font_files = theme.get("font_files", {})
    is_windows = platform.system() == "Windows"
    win_dir = Path(r"C:\Windows\Fonts")
    for name, paths in font_files.items():
        font_path = (win_dir / paths.get("windows", "")) if is_windows else Path(paths.get("linux", ""))
        if font_path.exists():
            try:
                pdfmetrics.registerFont(TTFont(name, str(font_path)))
            except Exception as e:
                print(f"Font error {name}: {e}")

def get_color(theme, key):
    return HexColor(theme["colors"][key])

def get_font(theme, key):
    f = theme["fonts"][key]
    return f["name"], f["size"]

def wrap_text(text, font, size, max_width, c):
    if not text:
        return []
    words = str(text).split()
    lines, current = [], ""
    for w in words:
        test = (current + " " + w).strip()
        if c.stringWidth(test, font, size) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines

def level_color_key(level):
    return "level_intermediate" if str(level).lower() == "intermediate" else "level_beginner"

def text_color_key(level):
    return "level_text_dark" if level == "Intermediate" else "level_text_light"

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def load_poses():
    """Load all poses from JSON files, sort by level, assign numbers."""
    poses = [load_json(p) for p in sorted(POSES_DIR.glob("*.json"))]
    level_order = {"beginner": 0, "intermediate": 1, "advanced": 2}
    def sort_key(p):
        level = str(p.get("level", "intermediate")).lower().strip()
        return (level_order.get(level, 1), p.get("sanskrit", ""))
    poses.sort(key=sort_key)
    for i, p in enumerate(poses, 1):
        p["num"] = i
    return poses

def get_pose_field(pose, field, lang):
    if lang == "en":
        return pose.get(f"{field}_en") or (
            translate_list(pose.get(field)) if isinstance(pose.get(field), list)
            else translate_text(pose.get(field, ""))
        )
    return pose.get(field, [] if field.startswith("steps") else "")

# ---------------------------------------------------------------------------
# Card drawing
# ---------------------------------------------------------------------------

def draw_page_number(c, w, h, theme):
    c.setFont("Helvetica", 4)
    c.setFillColor(get_color(theme, "header_text"))
    c.drawRightString(w - 1.5*MM, h - 2.5*MM, str(c.getPageNumber()))

def draw_header(c, width, height, height_mm, bg_color, text_color, title, subtitle, theme):
    c.setFillColor(bg_color)
    c.rect(0, height - height_mm * MM, width, height_mm * MM, fill=1, stroke=0)
    c.setFillColor(text_color)
    fn, fs = get_font(theme, "header_title")
    c.setFont(fn, fs)
    c.drawString(theme["card"]["inset_mm"] * MM, height - 4 * MM, title)
    fn, fs = get_font(theme, "header_subtitle")
    c.setFont(fn, fs)
    c.drawString(theme["card"]["inset_mm"] * MM, height - 7.5 * MM, subtitle)

def create_directory_card(c, w, h, poses, theme, lang, title_suffix="", card_num=1):
    """Create a directory card listing all poses with thumbnails."""
    inset = theme["card"]["inset_mm"] * MM
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 12, get_color(theme, "header_background"),
                get_color(theme, "header_text"), lang["title"] + title_suffix, lang["subtitle"], theme)
    # Card number upper right
    c.setFont("Helvetica-Bold", 5)
    c.setFillColor(get_color(theme, "header_text"))
    c.drawRightString(w - 1.5*MM, h - 2.5*MM, str(card_num))


    y = h - 15 * MM
    fn, fs = get_font(theme, "dir_heading")
    c.setFont(fn, fs)
    c.setFillColor(get_color(theme, "text"))
    c.drawString(inset, y, lang["directory"])
    y -= 2.5 * MM
    c.setStrokeColor(get_color(theme, "line"))
    c.line(inset, y, w - inset, y)
    y -= 2.2 * MM

    col_width = (w - 2 * inset) / 2
    mid = (len(poses) + 1) // 2
    for col_idx, col_poses in enumerate([poses[:mid], poses[mid:]]):
        x = inset + col_idx * col_width
        yy = y
        line_h = 2.6 * MM
        two_lines_h = line_h * 2
        thumb = two_lines_h * 0.9
        for p in col_poses:
            fn, fs = get_font(theme, "dir_entry_number")
            c.setFont(fn, fs)
            c.setFillColor(get_color(theme, "accent_working"))
            c.drawString(x, yy, f"{p['num']:02d}")
            img_name = p.get("img") or p.get("img_cat")
            thumb_x = x + 4.0*MM
            if img_name:
                img_path = IMG_DIR / img_name
                if img_path.exists():
                    try:
                        c.drawImage(ImageReader(str(img_path)), thumb_x, yy - thumb + 0.8*MM,
                                    width=thumb, height=thumb, preserveAspectRatio=True, mask="auto")
                    except Exception:
                        pass
            fn, fs = get_font(theme, "dir_entry_name")
            c.setFont(fn, fs)
            lc = get_color(theme, level_color_key(p["level"]))
            c.setFillColor(lc)
            name_x = thumb_x + thumb + 1.2*MM
            c.drawString(name_x, yy, p["sanskrit"])
            yy -= line_h
            c.drawString(name_x, yy, p.get("de", ""))
            yy -= line_h + 1.2*MM

    legend_y = 5.0 * MM
    fn, fs = get_font(theme, "dir_footer")
    c.setFont(fn, fs)
    c.setFillColor(get_color(theme, "level_beginner"))
    c.drawString(inset, legend_y, lang["beginner"])
    c.setFillColor(get_color(theme, "level_intermediate"))
    c.drawString(inset + 9 * MM, legend_y, lang["intermediate"])
    c.setFillColor(get_color(theme, "accent_relax"))
    c.setFont(fn, 2.8)
    c.drawCentredString(w / 2, 2.2 * MM, f"Version {theme.get('version', '1.1.0')}")


def create_grouped_directory_card(c, w, h, poses, theme, lang, title_suffix="", allowed_categories=None, card_num=1):
    """Create a directory card grouping poses by category."""
    inset = theme["card"]["inset_mm"] * MM
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 12, get_color(theme, "header_background"),
                get_color(theme, "header_text"), lang["title"] + title_suffix, "Gruppen", theme)
    # Card number
    c.setFont("Helvetica-Bold", 5)
    c.setFillColor(get_color(theme, "header_text"))
    c.drawRightString(w - 1.5*MM, h - 2.5*MM, str(card_num))

    y = h - 14 * MM
    fn, fs = get_font(theme, "dir_heading")
    c.setFont(fn, fs)
    c.setFillColor(get_color(theme, "text"))
    c.drawString(inset, y, "Yoga-Gruppen")
    y -= 2.0 * MM
    c.setStrokeColor(get_color(theme, "line"))
    c.line(inset, y, w - inset, y)
    y -= 2.5 * MM

    from collections import OrderedDict
    category_order = ["Liegend", "Seated", "Standing", "Forward Bends", "Back Bends", "Balancing", "Twists", "Inversions"]
    de_names = {
        "Liegend": "Liegend",
        "Seated": "Sitzend",
        "Standing": "Stehend",
        "Forward Bends": "Vorbeugen",
        "Back Bends": "Rückbeugen",
        "Balancing": "Balance",
        "Twists": "Drehungen",
        "Inversions": "Umkehrhaltungen",
    }
    category_map = OrderedDict()
    for cat in category_order:
        if allowed_categories is None or cat in allowed_categories:
            category_map[cat] = []
    for p in poses:
        cats = p.get("category") if isinstance(p.get("category"), list) else [p.get("category")]
        for cat in cats:
            if cat in category_map:
                category_map[cat].append(p)

    col_width = (w - 2 * inset - 2*MM) / 2
    entry_h = 2.2 * MM
    heading_h = 2.4 * MM
    category_gap = 1.0 * MM
    col_idx = 0
    x = inset
    yy = y
    bottom = 8 * MM

    shown_categories = set()
    for cat, cat_poses in category_map.items():
        if not cat_poses or cat in shown_categories:
            continue
        shown_categories.add(cat)
        needed = heading_h + len(cat_poses) * entry_h + category_gap
        if yy - needed < bottom and col_idx == 0:
            col_idx = 1
            x = inset + col_width + 2*MM
            yy = y
        if yy - needed < bottom:
            break
        fn, fs = get_font(theme, "dir_heading")
        c.setFont(fn, fs * 0.75)
        c.setFillColor(get_color(theme, "accent_working"))
        c.drawString(x, yy, de_names.get(cat, cat))
        yy -= heading_h
        for p in cat_poses:
            fn, fs = get_font(theme, "dir_entry_number")
            c.setFont(fn, fs * 0.7)
            c.setFillColor(get_color(theme, "accent_working"))
            c.drawString(x, yy, f"{p['num']:02d}")
            img_name = p.get("img") or p.get("img_cat")
            thumb = entry_h * 1.2
            thumb_x = x + 3.5*MM
            if img_name:
                img_path = IMG_DIR / img_name
                if img_path.exists():
                    try:
                        c.drawImage(ImageReader(str(img_path)), thumb_x, yy - thumb * 0.2,
                                    width=thumb, height=thumb, preserveAspectRatio=True, mask="auto")
                    except Exception:
                        pass
            fn, fs = get_font(theme, "dir_entry_name")
            c.setFont(fn, fs * 0.65)
            c.setFillColor(get_color(theme, "text"))
            c.drawString(thumb_x + thumb + 0.8*MM, yy, p["sanskrit"])
            yy -= entry_h
        yy -= category_gap

    fn, fs = get_font(theme, "dir_footer")
    c.setFont(fn, 2.2)
    c.setFillColor(get_color(theme, "accent_relax"))
    c.drawCentredString(w / 2, 1.5 * MM, f"Version {theme.get('version', '1.1.0')}")

def create_front_card(c, w, h, pose, theme, lang, card_num=1):
    """Create the front side of a pose card with image and muscles."""
    inset = theme["card"]["inset_mm"] * MM
    layout = theme["layout"]
    lc = get_color(theme, level_color_key(pose["level"]))
    tc = get_color(theme, text_color_key(pose["level"]))
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 11, lc, tc,
                f"{pose['num']}. {pose['sanskrit']}",
                f"{pose.get('de','')} · {pose.get('en','')}", theme)
    # Card number upper right
    c.setFont("Helvetica-Bold", 5)
    c.setFillColor(tc)
    c.drawRightString(w - 1.5*MM, h - 2.5*MM, str(card_num))
    # Version at bottom
    c.setFont("Helvetica", 2.5)
    c.setFillColor(get_color(theme, "accent_relax"))
    c.drawCentredString(w / 2, 1.5 * MM, f"Version {theme.get('version', '1.1.0')}")


    y = h - 12.5 * MM
    # Image
    if pose.get("img_cat") and pose.get("img_cow"):
        img_h = layout["front_dual_image_height_mm"] * MM
        img_w = (w - 2 * inset - 1.2 * MM) / 2
        for i, key in enumerate(["img_cat", "img_cow"]):
            img = ImageReader(str(IMG_DIR / pose[key]))
            c.drawImage(img, inset + i * (img_w + 1.2 * MM), y - img_h,
                        width=img_w, height=img_h, preserveAspectRatio=True, mask="auto")
        c.setFillColor(get_color(theme, "text"))
        c.setFont(*get_font(theme, "body"))
        c.drawCentredString(inset + img_w / 2, y - img_h - 1.8 * MM, lang["cat"])
        c.drawCentredString(inset + img_w + 1.2 * MM + img_w / 2, y - img_h - 1.8 * MM, lang["cow"])
    elif pose.get("img"):
        img_path = IMG_DIR / pose["img"]
        if img_path.exists():
            img = ImageReader(str(img_path))
            img_h = layout["front_image_height_mm"] * MM
            c.drawImage(img, inset, y - img_h, width=w - 2 * inset, height=img_h,
                        preserveAspectRatio=True, mask="auto")

    # Muscles at bottom
    my = 18 * MM
    c.setFillColor(get_color(theme, "text"))
    c.setFont(*get_font(theme, "muscle_title"))
    c.drawString(inset, my, lang["muscles"])
    my -= 2.2 * MM
    c.setFont(*get_font(theme, "muscle_body"))
    for color_key, label_key, field in [
        ("accent_working", "working", "working"),
        ("accent_stretch", "stretch", "stretch"),
        ("accent_relax", "relax", "relax"),
    ]:
        c.setFillColor(get_color(theme, color_key))
        c.drawString(inset, my, lang[label_key])
        c.setFillColor(get_color(theme, "text"))
        lines = wrap_text(pose.get(field, ""), *get_font(theme, "muscle_body"), w - 2 * inset - 14 * MM, c)
        if lines:
            c.drawString(inset + 13 * MM, my, lines[0])
        my -= 1.9 * MM

def create_back_card(c, w, h, pose, theme, lang):
    """Create the back side of a pose card with instructions."""
    inset = theme["card"]["inset_mm"] * MM
    layout = theme["layout"]
    lc = get_color(theme, level_color_key(pose["level"]))
    tc = get_color(theme, text_color_key(pose["level"]))
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 10, lc, tc, f"{pose['num']}. {pose['sanskrit']}", lang["back_header"], theme)

    # Thumbnail
    img_file = IMG_DIR / (pose.get("img") or pose.get("img_cat") or "")
    if img_file.exists():
        ts = layout["back_thumbnail_size_mm"] * MM
        tx, ty = w - ts - 1.5 * MM, h - 9 * MM
        c.setFillColor(lc)
        c.roundRect(tx, ty, ts, ts, 1.5 * MM, fill=1, stroke=0)
        c.saveState()
        pth = c.beginPath()
        pth.roundRect(tx, ty, ts, ts, 1.5 * MM)
        c.clipPath(pth, stroke=0, fill=0)
        c.drawImage(ImageReader(str(img_file)), tx, ty, width=ts, height=ts,
                    preserveAspectRatio=True, mask="auto")
        c.restoreState()

    # Content
    top = h - layout["back_content_top_offset_mm"] * MM
    bottom = layout["back_footer_height_mm"] * MM
    fields = [
        ("entry", "steps_in", "level_beginner", True),
        ("in_pose", "in_pose", "accent_stretch", False),
        ("breath", "atem", "accent_stretch", False),
        ("exit", "steps_out", "accent_working", True),
    ]
    sections = []
    for title_key, field, color_key, is_list in fields:
        content = get_pose_field(pose, field, LANGUAGE)
        if content:
            sections.append((lang[title_key], get_color(theme, color_key), content if is_list else [content], is_list))

    if not sections:
        return
    sh = (top - bottom) / len(sections)
    y = top
    for title, color, items, is_bullets in sections:
        c.setFillColor(color)
        c.setFont(*get_font(theme, "section_title"))
        c.drawString(inset, y, title)
        ty = y - 2.6 * MM
        c.setFont(*get_font(theme, "body"))
        c.setFillColor(get_color(theme, "text"))
        for item in items:
            for line in wrap_text(("• " if is_bullets else "") + str(item), *get_font(theme, "body"), w - 2 * inset - 3 * MM, c):
                if ty < y - sh + 4 * MM:
                    break
                c.drawString(inset + 2.5 * MM, ty, line)
                ty -= 1.8 * MM
        y -= sh

    # Footer
    c.setFillColor(get_color(theme, "footer_contra"))
    c.rect(0, 0, w, layout["back_footer_height_mm"] * MM, fill=1, stroke=0)
    c.setFillColor(get_color(theme, "accent_working"))
    c.setFont(*get_font(theme, "footer_title"))
    c.drawString(inset, 8 * MM, lang["contraindications"])
    c.setFillColor(get_color(theme, "text"))
    c.setFont(*get_font(theme, "footer_body"))
    contra = get_pose_field(pose, "contra", LANGUAGE)
    for i, line in enumerate(wrap_text(contra, *get_font(theme, "footer_body"), w - 2 * inset, c)[:2]):
        c.drawString(inset, 6 * MM - i * 1.7 * MM, line)

def create_sun_front(c, w, h, theme, lang):
    inset = theme["card"]["inset_mm"] * MM
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 11, get_color(theme, "level_intermediate"),
                get_color(theme, "level_text_dark"), "21. Surya Namaskar", lang["sun_subtitle"], theme)
    # Simplified sequence grid placeholder
    c.setFillColor(get_color(theme, "text"))
    c.setFont(*get_font(theme, "section_title"))
    c.drawString(inset, h - 20 * MM, lang["sun_flow"])

def create_sun_back(c, w, h, theme, lang):
    inset = theme["card"]["inset_mm"] * MM
    c.setFillColor(get_color(theme, "background"))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    draw_header(c, w, h, 10, get_color(theme, "level_intermediate"),
                get_color(theme, "level_text_dark"), "21. Surya Namaskar", lang["sun_back_header"], theme)
    y = h - 14 * MM
    c.setFillColor(get_color(theme, "text"))
    c.setFont(*get_font(theme, "sun_section"))
    c.drawString(inset, y, lang["sun_flow"])
    y -= 2.5 * MM
    c.setFont(*get_font(theme, "sun_body"))
    for step in [
        "1. Tadasana – Einatmen", "2. Arme hoch – Einatmen", "3. Vorbeuge – Ausatmen",
        "4. Halbe Vorbeuge – Einatmen", "5. Plank/Chaturanga – Ausatmen", "6. Up-Dog/Kobra – Einatmen",
        "7. Down-Dog – Ausatmen", "8. Vorbeuge – Ausatmen", "9. Halbe Vorbeuge – Einatmen",
        "10. Arme hoch – Einatmen", "11.–12. Tadasana",
    ]:
        c.drawString(inset, y, step)
        y -= 2.0 * MM
    c.setFillColor(get_color(theme, "footer_sequence"))
    c.rect(0, 0, w, 10 * MM, fill=1, stroke=0)
    c.setFillColor(get_color(theme, "level_beginner"))
    c.setFont(*get_font(theme, "footer_title"))
    c.drawString(inset, 7 * MM, lang["sun_level"])
    c.setFillColor(get_color(theme, "text"))
    c.setFont(*get_font(theme, "footer_body"))
    c.drawString(inset, 4.5 * MM, lang["sun_contra"])

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    theme = load_json(THEME_FILE)
    layout = load_json(LAYOUT_FILE)
    theme.update(layout)  # merge card + layout
    register_fonts(theme)
    lang = load_json(LANG_DIR / f"{LANGUAGE}.json")
    poses = load_poses()

    card_w = theme["card"]["width_mm"] * MM
    card_h = theme["card"]["height_mm"] * MM
    # Build number
    build_file = Path("buildnumber.txt")
    build = int(build_file.read_text().strip()) if build_file.exists() else 2001
    build_file.write_text(str(build + 1))
    base_version = theme.get("version", "1.1.0")
    version = f"{base_version}.{build}"
    theme["version"] = version
    output_dir = BASE_DIR / "output"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"Yoga_Posen_Starter_Set_{version}.pdf"
    c = canvas.Canvas(str(output_path), pagesize=(card_w, card_h))

    # Directory: split across as many cards as needed
    available = card_h - 18*MM - 12*MM  # header + legend space
    entry_h = 6.5 * MM
    max_per_card = int(available / entry_h) * 2  # two columns
    num_dir_cards = max(1, (len(poses) + max_per_card - 1) // max_per_card)
    card_counter = 1
    for i in range(num_dir_cards):
        start = i * max_per_card
        end = start + max_per_card
        chunk = poses[start:end]
        suffix = f" ({i+1}/{num_dir_cards})" if num_dir_cards > 1 else ""
        create_directory_card(c, card_w, card_h, chunk, theme, lang, title_suffix=suffix, card_num=card_counter)
        c.showPage()
        # Blank back side (no card number)
        c.setFillColor(get_color(theme, "background"))
        c.rect(0, 0, card_w, card_h, fill=1, stroke=0)
        c.showPage()
        card_counter += 1
    # Grouped directory - split across multiple front cards if needed
    category_order = ["Liegend", "Seated", "Standing", "Forward Bends", "Back Bends", "Balancing", "Twists", "Inversions"]
    # Use 2 cards to show all categories
    chunk_size = 3
    cards = [category_order[i:i+chunk_size] for i in range(0, len(category_order), chunk_size)]
    for i, card_cats in enumerate(cards):
        # Only include poses under their primary category for this card
        chunk_poses = []
        for p in poses:
            cats = p.get("category") if isinstance(p.get("category"), list) else [p.get("category")]
            # Find the first category that matches this card
            for cat in card_cats:
                if cat in cats:
                    chunk_poses.append(p)
                    break
        suffix = f" – Gruppen ({i+1}/{len(cards)})"
        create_grouped_directory_card(c, card_w, card_h, chunk_poses, theme, lang, title_suffix=suffix, allowed_categories=card_cats, card_num=card_counter)
        c.showPage()
        # Blank back
        c.setFillColor(get_color(theme, "background"))
        c.rect(0, 0, card_w, card_h, fill=1, stroke=0)
        c.showPage()
        card_counter += 1

    # Ensure pose cards start on the front side of a card
    # pages so far: num_dir_cards + (1 if odd else 0) + 1 for grouped
    pages_before_poses = num_dir_cards + (1 if num_dir_cards % 2 == 1 else 0) + 1
    for idx, pose in enumerate(poses):
        create_front_card(c, card_w, card_h, pose, theme, lang, card_num=card_counter)
        card_counter += 1
        c.showPage()
        create_back_card(c, card_w, card_h, pose, theme, lang)
        c.showPage()

    c.save()
    print(f"PDF: {output_path} ({output_path.stat().st_size} bytes)")
    print(f"Language: {LANGUAGE} | Poses: {len(poses)} | Version: {theme.get('version')}")

if __name__ == "__main__":
    main()
