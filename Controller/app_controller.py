from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from Controller.calculations import active_colors, clamp, detect_group, recommendations, sort_palette
from Model.color_repository import ColorRepository
from Model.models import ColorEntry


@dataclass
class Response:
    status: int
    content_type: str
    body: bytes


class AppController:
    def __init__(self, project_root: Path) -> None:
        self._project_root = project_root
        self._view_root = project_root / "View"
        self._templates_root = self._view_root / "templates"
        self._static_root = self._view_root / "static"
        self._repository = ColorRepository(project_root / "Model" / "data" / "ak_colors.json")

    def handle_get(self, raw_path: str) -> Response:
        parsed = urlparse(raw_path)
        route = parsed.path
        query = parse_qs(parsed.query)

        if route == "/" or route == "/index.html":
            return self._serve_template("index.html")

        if route.startswith("/static/"):
            filename = route.removeprefix("/static/")
            return self._serve_static(filename)

        if route == "/api/palette":
            return self._api_palette()

        if route == "/api/state":
            return self._api_state(query)

        return Response(404, "application/json; charset=utf-8", b'{"error":"not found"}')

    def _serve_template(self, template_name: str) -> Response:
        target = self._templates_root / template_name
        if not target.exists() or not target.is_file():
            return Response(404, "text/plain; charset=utf-8", b"Template not found")
        return Response(200, "text/html; charset=utf-8", target.read_bytes())

    def _serve_static(self, filename: str) -> Response:
        target = (self._static_root / filename).resolve()
        if self._static_root.resolve() not in target.parents and target != self._static_root.resolve():
            return Response(403, "text/plain; charset=utf-8", b"Forbidden")

        if not target.exists() or not target.is_file():
            return Response(404, "text/plain; charset=utf-8", b"Static file not found")

        if target.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif target.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        else:
            content_type = "application/octet-stream"
        return Response(200, content_type, target.read_bytes())

    def _api_palette(self) -> Response:
        colors = sort_palette(self._repository.all_colors())
        payload = [self._to_view_dict(color) for color in colors]
        return self._json(payload)

    def _api_state(self, query: dict[str, list[str]]) -> Response:
        shape = query.get("shape", ["triangle"])[0]
        if shape not in {"triangle", "quad"}:
            shape = "triangle"

        rotation_raw = query.get("rotation", ["0"])[0]
        try:
            rotation = float(rotation_raw)
        except ValueError:
            rotation = 0.0
        rotation = clamp(rotation, 0.0, 359.0)

        palette = sort_palette(self._repository.all_colors())
        active = active_colors(shape, rotation, palette)
        picks = recommendations(active, palette, shape)

        main_color = active[0] if active else None

        payload = {
            "shape": shape,
            "rotation": rotation,
            "mainColorId": main_color.id if main_color else None,
            "activeColors": [self._to_view_dict(item) for item in active],
            "recommendations": self._serialize_recommendations(picks),
        }
        return self._json(payload)

    def _to_view_dict(self, color: ColorEntry) -> dict[str, object]:
        group_key = detect_group(color.hue, color.saturation)
        return color.to_view_dict(group_key)

    def _serialize_recommendations(
        self,
        payload: dict[str, object] | None,
    ) -> dict[str, object] | None:
        if not payload:
            return None

        received = payload.get("received", [])
        per_color = payload.get("per_color", [])

        return {
            "receivedColors": [
                {"label": label, "color": self._to_view_dict(color)} for label, color in received
            ],
            "recommendationBlocks": [
                {
                    "label": block["label"],
                    "baseColor": self._to_view_dict(block["base"]),
                    "recipes": [
                        {"label": recipe_label, "color": self._to_view_dict(recipe_color)}
                        for recipe_label, recipe_color in block["recipes"]
                    ],
                }
                for block in per_color
            ],
        }

    @staticmethod
    def _json(payload: object) -> Response:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        return Response(200, "application/json; charset=utf-8", body)
