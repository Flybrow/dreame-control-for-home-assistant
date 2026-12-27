"""Textes convertis en tracés (police Inter, licence OFL) : l'image ne dépend d'aucune police du visiteur."""

from dataclasses import dataclass
from pathlib import Path

import uharfbuzz as hb

from .svg import num

# Coordonnées entières, au 1/20 de pixel.
UNIT = 20


@dataclass(frozen=True)
class Style:
    size: float
    weight: int
    spacing: float = 0
    """Espacement des lettres (part de la taille)."""


@dataclass(frozen=True)
class Outline:
    path: str
    width: float

    def at(self, x: float, y: float, fill: str) -> str:
        """Texte posé sur la ligne y, à partir de x."""
        return f'<path transform="translate({num(x)} {num(y)})scale({num(1 / UNIT)})" fill="{fill}" d="{self.path}"/>'


class _Pen:
    """Dessin d'un caractère en coordonnées relatives."""

    def __init__(self, scale: float, x: float) -> None:
        self.scale, self.x = scale, x
        self.path = ""
        self.last = self.start = (0, 0)

    def _command(self, letter: str, *points) -> None:
        text = ""
        for point in points:
            target = (round((point[0] * self.scale + self.x) * UNIT), round(-point[1] * self.scale * UNIT))
            for value, origin in zip(target, (0, 0) if letter == "M" else self.last, strict=True):
                text += f"{' ' if text and value >= origin else ''}{value - origin}"
        if letter == "l" and target == self.last:
            return
        self.path += letter + text
        self.last = target
        if letter == "M":
            self.start = target

    def moveTo(self, point) -> None:
        self._command("M", point)

    def lineTo(self, point) -> None:
        self._command("l", point)

    def qCurveTo(self, *points) -> None:
        self._command("q", *points)

    def curveTo(self, *points) -> None:
        self._command("c", *points)

    def closePath(self) -> None:
        self.path += "z"
        self.last = self.start

    def endPath(self) -> None:
        pass


class Typeface:
    def __init__(self, path: Path) -> None:
        self.face = hb.Face(hb.Blob.from_file_path(str(path)))

    def _font(self, style: Style) -> hb.Font:
        font = hb.Font(self.face)
        # Dessin des lettres adapté à la taille (axe « opsz » d'Inter, de 14 à 32).
        font.set_variations({"wght": style.weight, "opsz": max(14, min(32, style.size))})
        return font

    def centred(self, character: str, style: Style, x: float, y: float, fill: str) -> str:
        """Caractère seul, centré sur un point d'après son dessin (et non son avance, qui compte ses marges)."""
        font = self._font(style)
        box = font.get_glyph_extents(font.get_nominal_glyph(ord(character)))
        scale = style.size / self.face.upem
        # y_bearing : haut du caractère, mesuré vers le haut ; height est négatif.
        left, middle = box.x_bearing + box.width / 2, box.y_bearing + box.height / 2
        return self.outline(character, style).at(x - left * scale, y + middle * scale, fill)

    def outline(self, text: str, style: Style) -> Outline:
        font = self._font(style)
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(font, buffer, {"kern": True, "liga": False})
        scale, x, path = style.size / self.face.upem, 0.0, ""
        for glyph, position in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
            if glyph.codepoint == 0:
                raise ValueError(f"caractère absent de la police : {text!r}")
            pen = _Pen(scale, x + position.x_offset * scale)
            font.draw_glyph_with_pen(glyph.codepoint, pen)
            path += pen.path
            x += position.x_advance * scale + style.spacing * style.size
        return Outline(path, x - style.spacing * style.size)
