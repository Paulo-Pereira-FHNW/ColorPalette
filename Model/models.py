from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ColorEntry:
    id: str
    name: str
    article_number: str
    line: str
    red: int
    green: int
    blue: int
    hue: float
    saturation: float
    value: float

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "ColorEntry":
        return cls(
            id=str(payload["id"]),
            name=str(payload["name"]),
            article_number=str(payload["articleNumber"]),
            line=str(payload["line"]),
            red=int(payload["red"]),
            green=int(payload["green"]),
            blue=int(payload["blue"]),
            hue=float(payload["hue"]),
            saturation=float(payload["saturation"]),
            value=float(payload["value"]),
        )

    def to_view_dict(self, group_key: str) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "articleNumber": self.article_number,
            "line": self.line,
            "red": self.red,
            "green": self.green,
            "blue": self.blue,
            "hue": self.hue,
            "saturation": self.saturation,
            "value": self.value,
            "groupKey": group_key,
            "hexColor": f"#{self.red:02x}{self.green:02x}{self.blue:02x}",
        }
