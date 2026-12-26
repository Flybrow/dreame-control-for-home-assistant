"""Captures de l'interface (frontend/demo/header/capture.mjs), recadrées et encodées en WebP."""

import base64
import io
import json
from pathlib import Path

from PIL import Image, ImageChops

from .svg import num

# Bords des recadrages sur un multiple de 6 pixels (5 unités à la densité 1,2) : pixels de l'image et
# de l'écran alignés.
GRID = 6


def _webp(image: Image.Image, **options) -> bytes:
    out = io.BytesIO()
    image.save(out, "WEBP", method=6, **options)
    return out.getvalue()


def _encode(image: Image.Image, quality: int) -> bytes:
    """Sans perte (texte net) si ce n'est guère plus lourd : couleurs arrondies à 4/255 près, invisible."""
    lossy = _webp(image, quality=quality)
    rounding = [min(255, round(v / 4) * 4) for v in range(256)] * 3
    if image.mode == "RGBA":
        rounding += range(256)
    lossless = _webp(image.point(rounding), lossless=True, quality=100)
    return lossless if len(lossless) <= len(lossy) * 1.15 else lossy


class Captures:
    """Captures d'une langue ; `data` : positions relevées dans la page."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.data = json.loads((folder / "data.json").read_text(encoding="utf-8"))
        self.scale = self.data["view"]["deviceScaleFactor"]

    def _read(self, name: str) -> Image.Image:
        return Image.open(self.folder / f"{name}.png")

    def _changed(self, image: Image.Image, other: Image.Image) -> tuple[int, int, int, int]:
        """Rectangle qui diffère entre deux captures de même origine, marge comprise."""
        difference = ImageChops.difference(image, other.crop((0, 0, *image.size)))
        x0, y0, x1, y1 = difference.point(lambda v: 255 if v > 3 else 0).getbbox()
        return (
            max(0, (x0 - 2) // GRID * GRID),
            max(0, (y0 - 2) // GRID * GRID),
            min(image.width, -(-(x1 + 2) // GRID) * GRID),
            min(image.height, -(-(y1 + 2) // GRID) * GRID),
        )

    def image(self, name: str, *, changed_from: str = "", height: float = 0, quality: int = 86, cls: str = "") -> str:
        """Balise <image> ; `changed_from` : seulement ce qui change par rapport à cette autre capture."""
        image = self._read(name)
        x, y = self.data["shots"][name]["x"], self.data["shots"][name]["y"]
        if changed_from:
            box = self._changed(image, self._read(changed_from))
            image = image.crop(box)
            x += box[0] / self.scale
            y += box[1] / self.scale
        if height:
            image = image.crop((0, 0, image.width, min(image.height, round(height * self.scale))))
        content = base64.b64encode(_encode(image, quality)).decode()
        attributes = f' class="{cls}"' if cls else ""
        for key, value in (("x", x), ("y", y), ("width", image.width / self.scale), ("height", image.height / self.scale)):
            attributes += f' {key}="{num(value)}"'
        return f'<image{attributes} preserveAspectRatio="none" href="data:image/webp;base64,{content}"/>'
