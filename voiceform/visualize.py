"""Pillow-only charts + CLI capture. Every number drawn comes from the
real evaluation run passed in by the CLI (seeded synthetic data)."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

_FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
BG = (18, 22, 30)
TEXT = (240, 244, 248)
MUTED = (180, 190, 200)
GREEN = (74, 222, 128)
BLUE = (56, 189, 248)
AMBER = (251, 191, 36)
RED = (248, 113, 113)
PURPLE = (192, 132, 252)
TEAL = (45, 212, 191)


def font(size: int):
    for p in _FONT_PATHS:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _canvas(w=920, h=560, title=""):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.text((24, 16), title, fill=TEXT, font=font(19))
    return img, d


def _bars(img, d, rows, peak=1.0, x0=250, width=430):
    for i, (label, value, colour, note) in enumerate(rows):
        y = 76 + i * 56
        d.text((36, y + 2), label, fill=TEXT, font=font(16))
        d.rectangle([x0, y, x0 + value / peak * width, y + 28],
                    fill=colour)
        d.text((x0 + value / peak * width + 12, y + 3), note,
               fill=MUTED, font=font(16))
    return img


def field_f1_chart(per_field: dict):
    img, d = _canvas(
        title="Per-field extraction F1 vs ground truth (synthetic)")
    colours = [GREEN, BLUE, TEAL, PURPLE, AMBER, GREEN, BLUE, TEAL]
    rows = [(name.replace("_", " "), v["f1"], colours[i],
             f"{v['f1']:.3f}")
            for i, (name, v) in enumerate(per_field.items())]
    return _bars(img, d, rows)


def language_chart(language_split: dict):
    img, d = _canvas(
        title="Exact-form rate by transcript language (synthetic)")
    colours = {"english": BLUE, "roman_urdu": GREEN, "mixed": AMBER}
    rows = []
    for name, v in language_split.items():
        rows.append((name.replace("_", " "), v["exact_form_rate"],
                     colours.get(name, TEAL),
                     f"{v['exact_form_rate']:.1%} exact, "
                     f"{v['field_accuracy']:.1%} fields "
                     f"(n={v['forms']})"))
    return _bars(img, d, rows)


def review_queue_chart(review: dict, fault_catch: dict):
    img, d = _canvas(
        title="Bad forms caught before the office (seeded faults)")
    rows = [("review precision", review["precision"], GREEN,
             f"{review['precision']:.1%}"),
            ("review recall", review["recall"], BLUE,
             f"{review['recall']:.1%} "
             f"({review['tp']}/{review['seeded_bad_forms']} bad)")]
    for fault, v in fault_catch.items():
        rows.append((fault.replace("_", " "), v["rate"], AMBER,
                     f"{v['caught']}/{v['forms']} caught"))
    return _bars(img, d, rows, x0=300, width=360)


def cli_capture(lines: list[str]):
    img, d = _canvas(w=920, h=44 + 26 * len(lines),
                     title="VoiceForm AI - real demo run")
    for i, line in enumerate(lines):
        colour = GREEN if line.startswith("$") else TEXT
        d.text((28, 58 + i * 26), line, fill=colour, font=font(15))
    return img
