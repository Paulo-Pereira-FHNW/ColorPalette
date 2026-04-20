from __future__ import annotations

import json
import re
from pathlib import Path

import fitz
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]


PDF_PATH = PROJECT_ROOT / "PDF" / "ACRYLICSCOLORCHART+EQUIVALENCES.pdf"
OUTPUT_PATH = PROJECT_ROOT / "Model" / "data" / "ak_colors.json"
RENDER_ZOOM = 2.0
SAMPLE_X = 175.0
SAMPLE_HALF_SIZE = 2


def clamp(value: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, value))


def rgb_to_hsv(red: int, green: int, blue: int) -> tuple[float, float, float]:
    r = clamp(red / 255.0, 0.0, 1.0)
    g = clamp(green / 255.0, 0.0, 1.0)
    b = clamp(blue / 255.0, 0.0, 1.0)

    maximum = max(r, g, b)
    minimum = min(r, g, b)
    delta = maximum - minimum

    if delta == 0:
        hue = 0.0
    elif maximum == r:
        hue = (60.0 * ((g - b) / delta) + 360.0) % 360.0
    elif maximum == g:
        hue = (60.0 * ((b - r) / delta) + 120.0) % 360.0
    else:
        hue = (60.0 * ((r - g) / delta) + 240.0) % 360.0

    saturation = 0.0 if maximum == 0 else delta / maximum
    value = maximum
    return hue, saturation, value


def _is_break_token(token: str) -> bool:
    upper = token.upper()
    if re.fullmatch(r"RC\d+", upper):
        return True
    if re.fullmatch(r"\d+[A-Z]?", upper):
        return True
    if re.fullmatch(r"(FS|RAL|RLM)\d+[A-Z]?", upper):
        return True
    if any(char.isdigit() for char in upper):
        if upper.startswith(("XF", "X", "LP")):
            return True
        if "-" in upper and upper.split("-", 1)[0] in {"XF", "X", "LP"}:
            return True
    return False


def parse_name(row: str) -> str:
    tokens = row.split()
    name_tokens: list[str] = []
    for token in tokens[1:]:
        if _is_break_token(token):
            break
        name_tokens.append(token)
    return " ".join(name_tokens).strip()


def detect_line(name: str) -> str:
    upper = name.upper()
    metallic_names = {
        "GOLD",
        "OLD GOLD",
        "RUSTY GOLD",
        "BRASS",
        "RUSTY BRASS",
        "BRONZE",
        "COPPER",
        "BURNT TIN",
        "METALLIC BLUE",
        "ASTRAL BERYLLIUM",
        "COBALT BLUE",
        "ANODIZED VIOLET",
        "FOUNDRY RED",
        "EMERALD METALLIC",
        "METALLIC GREEN",
        "PEARL",
        "ALUMINIUM",
        "DARK ALUMINIUM",
        "SILVER",
        "NATURAL STEEL",
        "OILY STEEL",
        "GUN METAL",
    }
    if upper.endswith(" INK"):
        return "Ink Colors"
    if upper == "RETARDER" or upper.endswith(" MEDIUM"):
        return "Auxiliary Products"
    if upper.startswith("CLEAR "):
        return "Clear Colors"
    if upper in metallic_names:
        return "Metallic Colors"
    return "3rd Gen Acrylics"


def render_page(page: fitz.Page) -> Image.Image:
    pixmap = page.get_pixmap(matrix=fitz.Matrix(RENDER_ZOOM, RENDER_ZOOM), alpha=False)
    return Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)


def sample_rgb(image: Image.Image, x: float, y: float) -> tuple[int, int, int]:
    sample_x = int(round(x * RENDER_ZOOM))
    sample_y = int(round(y * RENDER_ZOOM))
    red_total = green_total = blue_total = 0
    count = 0

    for delta_y in range(-SAMPLE_HALF_SIZE, SAMPLE_HALF_SIZE + 1):
        for delta_x in range(-SAMPLE_HALF_SIZE, SAMPLE_HALF_SIZE + 1):
            px = clamp(sample_x + delta_x, 0, image.width - 1)
            py = clamp(sample_y + delta_y, 0, image.height - 1)
            red, green, blue = image.getpixel((int(px), int(py)))
            if red == green == blue == 255:
                continue
            red_total += red
            green_total += green
            blue_total += blue
            count += 1

    if count == 0:
        return image.getpixel((sample_x, sample_y))

    return round(red_total / count), round(green_total / count), round(blue_total / count)


def build_palette() -> list[dict[str, object]]:
    doc = fitz.open(PDF_PATH)
    palette: list[dict[str, object]] = []

    for page in doc:
        image = render_page(page)
        page_words = page.get_text("words")
        article_words = [word for word in page_words if re.fullmatch(r"AK\d{5}", str(word[4]))]
        for article_word in article_words:
            article_number = str(article_word[4])
            row_center_y = (float(article_word[1]) + float(article_word[3])) / 2.0
            row_words = [
                (float(word[0]), str(word[4]))
                for word in page_words
                if abs(((float(word[1]) + float(word[3])) / 2.0) - row_center_y) < 1.0
            ]
            words_sorted = sorted(row_words, key=lambda item: item[0])
            row_text = " ".join(word for _, word in words_sorted)

            name = parse_name(row_text)
            line = detect_line(name)
            red, green, blue = sample_rgb(image, SAMPLE_X, row_center_y)
            hue, saturation, value = rgb_to_hsv(red, green, blue)
            palette.append(
                {
                    "id": article_number.lower(),
                    "name": name,
                    "articleNumber": article_number,
                    "line": line,
                    "red": red,
                    "green": green,
                    "blue": blue,
                    "hue": round(hue, 3),
                    "saturation": round(saturation, 3),
                    "value": round(value, 3),
                }
            )

    return palette


def main() -> None:
    palette = build_palette()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(palette, indent=2), encoding="utf-8")
    print(f"Geschrieben: {len(palette)} Eintraege nach {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
