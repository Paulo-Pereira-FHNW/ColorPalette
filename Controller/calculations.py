from __future__ import annotations

import math

from Model.models import ColorEntry


GROUP_ORDER = [
    "red",
    "orange",
    "yellow",
    "green",
    "cyan",
    "blue",
    "violet",
    "magenta",
    "neutral",
]


def clamp(value: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, value))


def hue_distance_deg(a: float, b: float) -> float:
    raw = abs(a - b) % 360.0
    return min(raw, 360.0 - raw)


def weighted_hsv_distance(
    hue_a: float,
    sat_a: float,
    val_a: float,
    hue_b: float,
    sat_b: float,
    val_b: float,
) -> float:
    dh = hue_distance_deg(hue_a, hue_b) / 180.0
    ds = sat_a - sat_b
    dv = val_a - val_b
    return math.sqrt(dh**2 + (ds * 0.4) ** 2 + (dv * 1.6) ** 2)


def detect_group(hue: float, saturation: float) -> str:
    if saturation < 0.12:
        return "neutral"

    normalized = (hue % 360.0 + 360.0) % 360.0
    if normalized >= 345.0 or normalized < 15.0:
        return "red"
    if normalized < 45.0:
        return "orange"
    if normalized < 75.0:
        return "yellow"
    if normalized < 165.0:
        return "green"
    if normalized < 195.0:
        return "cyan"
    if normalized < 255.0:
        return "blue"
    if normalized < 300.0:
        return "violet"
    if normalized < 345.0:
        return "magenta"
    return "neutral"


def _group_rank(group_key: str) -> int:
    try:
        return GROUP_ORDER.index(group_key)
    except ValueError:
        return 10_000


def sort_palette(colors: list[ColorEntry]) -> list[ColorEntry]:
    def key_func(color: ColorEntry) -> tuple[object, ...]:
        group_key = detect_group(color.hue, color.saturation)
        return (
            _group_rank(group_key),
            color.value,
            -color.saturation,
            color.article_number,
        )

    return sorted(colors, key=key_func)


def _node_spec(shape: str) -> list[tuple[float, float]]:
    if shape == "triangle":
        return [(270.0, 0.62), (30.0, 0.62), (150.0, 0.62)]
    return [(270.0, 0.62), (342.0, 0.62), (54.0, 0.62), (162.0, 0.62)]


def _closest_color(target_hue: float, target_value: float, palette: list[ColorEntry]) -> ColorEntry:
    best = palette[0]
    best_distance = float("inf")
    for color in palette:
        distance = weighted_hsv_distance(
            target_hue,
            0.65,
            target_value,
            color.hue,
            color.saturation,
            color.value,
        ) + hue_distance_deg(target_hue, color.hue) * 0.002

        if distance < best_distance:
            best_distance = distance
            best = color
    return best


def active_colors(shape: str, rotation_deg: float, palette: list[ColorEntry]) -> list[ColorEntry]:
    output: list[ColorEntry] = []
    for angle, radial in _node_spec(shape):
        hue = (angle - rotation_deg + 360.0) % 360.0
        value = 0.95 - radial * 0.55
        output.append(_closest_color(hue, value, palette))
    return output


def _closest_by_value_band(
    target: ColorEntry,
    candidates: list[ColorEntry],
    min_value: float,
    max_value: float,
    fallback: ColorEntry,
) -> ColorEntry:
    filtered = [item for item in candidates if min_value <= item.value <= max_value]
    if not filtered:
        return fallback

    best = filtered[0]
    best_distance = float("inf")
    for item in filtered:
        distance = weighted_hsv_distance(
            target.hue,
            target.saturation,
            target.value,
            item.hue,
            item.saturation,
            item.value,
        )
        if distance < best_distance:
            best_distance = distance
            best = item
    return best


def _ordered_active_colors(active: list[ColorEntry]) -> list[ColorEntry]:
    if not active:
        return []

    main = active[0]
    remaining = sorted(active[1:], key=lambda color: (color.value, color.article_number))
    return [main, *remaining]


def received_color_slots(active: list[ColorEntry], shape: str) -> list[tuple[str, ColorEntry]]:
    if not active:
        return []

    ordered_active = _ordered_active_colors(active)
    pivot = ordered_active[0]
    accents = ordered_active[1:]

    slots: list[tuple[str, ColorEntry]] = [("Primaerfarbe", pivot)]

    if shape == "quad" and len(accents) > 2:
        slots.append(("Sekundaerfarbe", accents[2]))

    if accents:
        slots.append(("Akzent 1", accents[0]))
    if len(accents) > 1:
        slots.append(("Akzent 2", accents[1]))

    return slots


def _pick_finish_color(
    target: ColorEntry,
    candidates: list[ColorEntry],
    min_value: float,
    max_value: float,
    saturation_bias: float,
    fallback: ColorEntry,
) -> ColorEntry:
    filtered = [item for item in candidates if min_value <= item.value <= max_value]
    if not filtered:
        return fallback

    best = filtered[0]
    best_distance = float("inf")
    for item in filtered:
        distance = weighted_hsv_distance(
            target.hue,
            target.saturation,
            target.value,
            item.hue,
            item.saturation,
            item.value,
        )
        distance += abs(item.saturation - saturation_bias) * 0.35
        if distance < best_distance:
            best_distance = distance
            best = item
    return best


def _pick_recipe_color(
    base: ColorEntry,
    candidates: list[ColorEntry],
    min_value: float,
    max_value: float,
    saturation_bias: float,
    fallback: ColorEntry,
) -> ColorEntry:
    return _pick_finish_color(
        base,
        candidates,
        clamp(min_value, 0.0, 1.0),
        clamp(max_value, 0.0, 1.0),
        clamp(saturation_bias, 0.0, 1.0),
        fallback,
    )


def recommendations(
    active: list[ColorEntry],
    palette: list[ColorEntry],
    shape: str,
) -> dict[str, object] | None:
    if not active:
        return None

    received_slots = received_color_slots(active, shape)
    occupied_ids = {color.id for _, color in received_slots}
    finish_candidates = [item for item in palette if item.id not in occupied_ids]
    if not finish_candidates:
        finish_candidates = [received_slots[0][1]]

    slot_specs = [
        ("Layer 1", 0.10, 0.22, -0.01),
        ("Layer 2", 0.22, 0.38, -0.03),
        ("Layer 3", 0.36, 0.58, -0.05),
        ("Glaze", 0.04, 0.18, 0.18),
        ("Shadow", -0.62, -0.32, 0.10),
    ]

    per_color_blocks: list[dict[str, object]] = []

    for slot_label, base_color in received_slots:
        used_ids: set[str] = set()
        recipe_slots: list[tuple[str, ColorEntry]] = []

        for name, min_delta, max_delta, sat_delta in slot_specs:
            available = [item for item in finish_candidates if item.id not in used_ids]
            if not available:
                available = finish_candidates

            picked = _pick_recipe_color(
                base_color,
                available,
                base_color.value + min_delta,
                base_color.value + max_delta,
                base_color.saturation + sat_delta,
                base_color,
            )
            used_ids.add(picked.id)
            recipe_slots.append((name, picked))

        per_color_blocks.append(
            {
                "label": slot_label,
                "base": base_color,
                "recipes": recipe_slots,
            }
        )

    return {
        "received": received_slots,
        "per_color": per_color_blocks,
    }
