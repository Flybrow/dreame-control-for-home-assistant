"""Animations CSS de l'en-tête : une classe par élément animé, une boucle par durée (voir Motion).

Le navigateur redessine toute l'image à chaque changement, jusqu'à 60 fois par seconde. Pour ménager
l'ordinateur du visiteur, les mouvements avancent par pas, tous sur la même cadence (FPS) ; seuls les
grands défilements, brefs, restent fluides.
"""

from dataclasses import dataclass

from .svg import num

FPS = 30
# Morceaux droits d'une courbe d'accélération découpée en pas.
PIECE = 5


@dataclass(frozen=True)
class Ease:
    """Courbe d'accélération (cubic-bezier) ; « fluid » : laissée au navigateur, sinon découpée en pas."""

    x1: float
    y1: float
    x2: float
    y2: float
    fluid: bool = False

    def css(self) -> str:
        return f"cubic-bezier({num(self.x1)},{num(self.y1)},{num(self.x2)},{num(self.y2)})"

    def at(self, x: float) -> float:
        """Avancement (0 à 1) quand la part x du temps est écoulée."""

        def bezier(a: float, b: float, u: float) -> float:
            return 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u * u * b + u**3

        low, high = 0.0, 1.0
        for _ in range(30):
            middle = (low + high) / 2
            if bezier(self.x1, self.x2, middle) < x:
                low = middle
            else:
                high = middle
        return bezier(self.y1, self.y2, high)


def blend(a, b, part: float):
    """Valeur entre a et b (nombres, ou suites de nombres)."""
    if isinstance(a, (int, float)):
        return a + (b - a) * part
    return tuple(blend(p, q, part) for p, q in zip(a, b, strict=True))


class Motion:
    """Animations d'une même durée, en boucle ; chaque méthode renvoie les classes à donner à l'élément."""

    def __init__(self, total: float, prefix: str) -> None:
        self.total = total
        self.prefix = prefix
        self.rules: list[str] = []

    def css(self) -> str:
        return f".{self.prefix}{{animation:{num(self.total)}s linear infinite}}" + "".join(self.rules)

    def add(self, frames, fps: int = FPS) -> str:
        """frames : [(instant, déclarations, courbe fluide jusqu'à la suivante, ou None)].

        Deux images au même instant : la valeur saute de la première à la seconde.
        """
        frames = sorted(((round(at * FPS), css, ease) for at, css, ease in frames), key=lambda frame: frame[0])
        end = round(self.total * FPS)
        if frames[0][0] > 0:
            frames.insert(0, (0, frames[0][1], None))
        if frames[-1][0] < end:
            frames.append((end, frames[-1][1], None))
        # Au plus deux images par instant : juste avant le saut, et après.
        kept = []
        for i, (at, css, ease) in enumerate(frames):
            if i == len(frames) - 1 or frames[i + 1][0] > at:
                kept.append((at, 0, css, ease))
            elif i and frames[i - 1][0] < at:
                kept.append((at, -0.001, css, None))
        body = ""
        for i, (at, shift, css, ease) in enumerate(kept):
            timing = ""
            if i + 1 < len(kept) and kept[i + 1][2] != css and not shift:
                steps = max(1, round((kept[i + 1][0] - at) * fps / FPS))
                timing = f";animation-timing-function:{ease.css() if ease else f'steps({steps})'}"
            body += f"{num(at / end * 100 + shift, 3)}%{{{css}{timing}}}"
        name = f"{self.prefix}{len(self.rules) + 1}"
        # Hors animation (« moins d'animations ») : l'état du début de la boucle.
        self.rules.append(f".{name}{{{kept[0][2]};animation-name:{name}}}@keyframes {name}{{{body}}}")
        return f"{self.prefix} {name}"

    def track(self, css, initial, changes, fps: int = FPS) -> str:
        """Valeur qui change : [(instant, durée, nouvelle valeur, courbe ou None)] ; css(valeur) → déclarations."""
        frames, value = [(0, css(initial), None)], initial
        for start, duration, target, ease in changes:
            if ease and not ease.fluid:
                steps = round(duration * FPS)
                for k in range(0, steps, PIECE):
                    frames.append((start + k / FPS, css(blend(value, target, ease.at(k / steps)) if k else value), None))
            else:
                frames.append((start, css(value), ease))
            frames.append((start + duration, css(target), None))
            value = target
        return self.add(frames, fps)

    def shown(self, start: float, end: float, fade: float = 0, fade_out: float | None = None) -> str:
        """Élément visible de start à end (start négatif : depuis la fin de la boucle précédente)."""
        on, off = "opacity:1;visibility:visible", "opacity:0;visibility:hidden"
        out = fade if fade_out is None else fade_out
        if start < 0:
            start += self.total
            frames = [(0, on), (end, on), (end + out, off), (start, off), (start + fade, on)]
        else:
            frames = [(0, off), (start, off), (start + fade, on), (end, on), (end + out, off)]
        return self.add([(at, css, None) for at, css in frames])
