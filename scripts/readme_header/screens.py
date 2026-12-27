"""Fenêtre de l'interface : écrans qui défilent, onglets et curseur (coordonnées de la page capturée)."""

from .captures import Captures
from .motion import Ease, Motion
from .robot import live
from .svg import BLUE, LIGHT, num

SLIDE = Ease(0.65, 0, 0.35, 1, fluid=True)
SCROLL = Ease(0.5, 0, 0.3, 1, fluid=True)
MOVE = Ease(0.45, 0.05, 0.25, 1)
DRAG = Ease(0.4, 0, 0.4, 1)
POP = Ease(0.2, 1.4, 0.4, 1)
OUT = Ease(0, 0, 0.58, 1)

RED = "#db4437"
CURSOR = '<path d="M0 0V21.5L5.2 16.6 8.6 24.6 12.6 22.9 9.2 15.1H16.3Z" fill="#fff" stroke="#0b1216" stroke-width="1.6" stroke-linejoin="round"/>'


def shift(point) -> str:
    return f"transform:translate({num(point[0], 1)}px,{num(point[1], 1)}px)"


def scale(value: float) -> str:
    return f"transform:scale({num(value)})"


def group(cls: str, *content: str) -> str:
    return f'<g class="{cls}">{"".join(content)}</g>'


class Window:
    """Contenu de la fenêtre et ses animations."""

    def __init__(self, captures: Captures) -> None:
        self.captures = captures
        self.data = data = captures.data
        self.times = times = data["times"]
        self.width, self.height = data["view"]["width"], data["view"]["height"]
        self.slides, self.slide = times["slides"], times["slide"]
        # Instant où chaque écran a fini de sortir.
        self.gone = [start + self.slide for start in self.slides]
        self.motion = Motion(times["total"], "m")
        self.ring, self.pulse = Motion(4, "r"), Motion(1.4, "p")
        self.spinning = self.ring.track(lambda turn: f"transform:rotate({num(turn)}deg)", 0, [(0, 4, 360, None)])
        self.pulsing = self.pulse.track(lambda v: f"opacity:{num(v[0])};{scale(v[1])}", (0.6, 1), [(0, 1.4, (0, 3), OUT)])
        # Même carte à plat sur les trois premiers écrans : le robot continue de l'un à l'autre.
        self.flat_map = live(self.motion, data["paths"]["flat"], data["cell"])
        self.flat_label = self._label("flat")

    def css(self) -> str:
        return self.motion.css() + self.ring.css() + self.pulse.css()

    def content(self) -> str:
        screens = (self._control(), self._editor(), self._schedules(), self._settings(), self._care(), self._history())
        return "".join(self._sliding(i, screen) for i, screen in enumerate(screens)) + self._tabs() + self._cursor()

    def _sliding(self, i: int, screen: str) -> str:
        """Écran qui arrive par la droite et repart par la gauche ; le retour au premier se fait en sens inverse."""

        def at(x: float) -> str:
            return f"transform:translate({num(x)}px)"

        right, left = at(self.width), at(-self.width)
        came, leaves = (self.slides[i - 1], self.slides[i])
        if i == 0:
            visible = self.motion.shown(-self.slide, self.gone[0])
            frames = [(0, at(0), None), (leaves, at(0), SLIDE), (self.gone[0], left, None), (came, left, SLIDE), (self.motion.total, at(0), None)]
        else:
            last = i == len(self.slides) - 1
            visible = self.motion.shown(came, self.gone[i])
            frames = [(0, right, None), (came, right, SLIDE), (self.gone[i - 1], at(0), None), (leaves, at(0), SLIDE), (self.gone[i], right if last else left, None), (self.gone[i], right, None)]
        return group(visible, group(self.motion.add(frames), screen))

    def _label(self, name: str) -> str:
        """Étiquette de la pièce en cours, avec sa pastille animée."""
        x, y = self.data["labels"][name]
        dot = f'r="4" fill="{BLUE}"'
        return f'{self.captures.image(name)}<g transform="translate({num(x)} {num(y)})"><circle class="{self.pulsing}" {dot}/><circle {dot}/></g>'

    def _control(self) -> str:
        """Carte en direct, chiffres mis à jour, puis bascule en 3D (image par image)."""
        image, shown = self.captures.image, self.motion.shown
        start, end = self.times["tilt"]
        frames = self.times["tiltFrames"]
        step = (end - start) / frames
        ring = self.data["ring"]
        middle = f'translate({num(ring["x"] + ring["w"] / 2)} {num(ring["y"] + ring["h"] / 2)})scale({num(ring["w"] / 100)})'
        return "".join((
            image("control"),
            image("control-later", changed_from="control", cls=shown(self.times["later"], self.gone[0], 0.3, 0)),
            f'<g transform="{middle}"><circle class="{self.spinning}" r="40" fill="none" stroke="{BLUE}" stroke-width="2" stroke-dasharray="10 14" opacity=".8"/></g>',
            group(shown(-self.slide, start), self.flat_map, self.flat_label),
            *(image(f"tilt{i}", quality=78, cls=shown(start + i * step, start + (i + 1) * step)) for i in range(frames)),
            group(shown(end, self.gone[0]), image("control-3d"), live(self.motion, self.data["paths"]["tilted"], self.data["cell"]), self._label("tilted")),
        ))

    def _editor(self) -> str:
        """Zone interdite ajoutée, glissée, puis enregistrée."""
        image, shown, gone = self.captures.image, self.motion.shown, self.gone[1]
        add, (drag, drop) = self.times["add"], self.times["drag"]
        a, b = self.data["drag"]
        corners = [(x - a[0], y - a[1]) for x, y in self.data["zone"]]

        def handle(i: int, content: str) -> str:
            return f'<g transform="translate({num(corners[i][0], 1)} {num(corners[i][1], 1)})">{content}</g>'

        grip = f'<circle r="11" fill="#1c1c1c" stroke="{BLUE}" stroke-width="2.5"/>'
        remove = f'<circle r="11" fill="{RED}"/><path d="M-4-4 4 4M4-4-4 4" stroke="#fff" stroke-width="2" stroke-linecap="round"/>'
        outline = " ".join(f"{num(x, 1)},{num(y, 1)}" for x, y in corners)
        zone = f'<polygon points="{outline}" fill="{RED}" fill-opacity=".22" stroke="{RED}" stroke-width="2"/>{handle(0, grip)}{handle(2, grip)}{handle(1, remove)}'
        moving = self.motion.track(shift, a, [(drag, drop - drag, b, DRAG), (gone, 0, a, None)])
        growing = self.motion.track(scale, 0.5, [(add, 0.22, 1, POP), (gone, 0, 0.5, None)])
        return "".join((
            image("editor"),
            image("editor-added", changed_from="editor", cls=shown(add, gone)),
            image("editor-saved", changed_from="editor-added", cls=shown(self.times["save"], gone, 0.12, 0)),
            self.flat_map,
            group(shown(add, gone, 0.12, 0), group(moving, group(growing, zone))),
            self.flat_label,
        ))

    def _schedules(self) -> str:
        """Programmation activée d'un appui."""
        on = self.motion.shown(self.times["toggle"], self.gone[2], 0.12, 0)
        return self.captures.image("schedules") + self.captures.image("schedules-on", changed_from="schedules", cls=on) + self.flat_map + self.flat_label

    def _settings(self) -> str:
        return self._scrolled("settings", self.times["scrollSettings"], 560, self.gone[3])

    def _care(self) -> str:
        whole = self.data["shots"]["care"]["h"] - (self.height - self.data["top"])
        return self._scrolled("care", self.times["scrollCare"], whole, self.gone[4])

    def _scrolled(self, name: str, span, distance: float, gone: float) -> str:
        """Page plus haute que la fenêtre, qui défile de `distance`."""
        start, end = span
        cls = self.motion.track(lambda y: f"transform:translateY({num(y)}px)", 0, [(start, end - start, -distance, SCROLL), (gone, 0, 0, None)])
        return group(cls, self.captures.image(name, height=distance + self.height - self.data["top"]))

    def _history(self) -> str:
        """Nettoyage passé ouvert : sa carte et son trajet."""
        opened = self.motion.shown(self.times["open"], self.gone[5], 0.2, 0)
        return self.captures.image("history") + self.captures.image("history-open", changed_from="history", cls=opened)

    def _tabs(self) -> str:
        """Bandeau : onglet allumé et trait qui suivent l'écran."""
        tabs = self.data["tabs"]

        def underline(i: int) -> str:
            return f'transform:translate({num(tabs[i]["x"])}px,102px)scale({num(tabs[i]["w"])},2)'

        content = self.captures.image("head")
        for i, end in enumerate(self.slides):
            start = self.slides[i - 1] if i else -self.slide
            content += self.captures.image(f"tab{i}", cls=self.motion.shown(start + 0.1, end + 0.15, 0.25))
        moves = [(start, self.slide, (i + 1) % len(tabs), SLIDE) for i, start in enumerate(self.slides)]
        return f'{content}<rect class="{self.motion.track(underline, 0, moves)}" width="1" height="1" fill="#fff"/>'

    def _cursor(self) -> str:
        """Curseur : déplacements jusqu'à chaque geste, appuis et onde de chaque appui."""
        times, slides, buttons = self.times, self.slides, self.data["buttons"]
        (grab, drop), (grabbed, dropped) = self.data["drag"], times["drag"]

        def tab(i: int):
            r = self.data["tabs"][i]
            return (r["x"] + r["w"] / 2 + 6, r["y"] + 27)

        def reach(point, event: float, duration: float, rest: float = 0.25):
            """Arrivée sur `point` un peu avant l'instant `event`, après un déplacement de `duration`."""
            return (event - rest - duration, duration, point, MOVE)

        moves = [
            reach(buttons["tilt"], times["tilt"][0], 1.45), reach(tab(1), slides[0], 1.2),
            reach(buttons["add"], times["add"], 0.8), reach(grab, grabbed, 0.8, 0.15), (grabbed, dropped - grabbed, drop, DRAG),
            reach(buttons["save"], times["save"], 0.7), reach(tab(2), slides[1], 0.7),
            reach(buttons["toggle"], times["toggle"], 0.8), reach(tab(3), slides[2], 1),
            reach((500, 400), times["scrollSettings"][0], 0.5, 0), reach(tab(4), slides[3], 0.65),
            reach((520, 420), times["scrollCare"][0], 0.55, 0), reach(tab(5), slides[4], 0.65),
            reach(buttons["entry"], times["open"], 0.65), reach(tab(0), slides[5], 0.75),
        ]  # fmt: skip
        moving = self.motion.track(shift, tab(0), moves)
        clicks = sorted(at - 0.1 for at in (times["tilt"][0], times["add"], times["save"], times["toggle"], times["open"], *slides))
        presses = [change for at in clicks for change in ((at - 0.1, 0.1, 0.84, None), (at, 0.16, 1, None))]
        presses += [(grabbed - 0.15, 0.1, 0.84, None), (dropped + 0.05, 0.12, 1, None)]
        pressed = self.motion.track(scale, 1, sorted(presses, key=lambda change: change[0]))
        waves = [change for at in clicks for change in ((at, 0, (0.7, 0.2), None), (at, 0.5, (0, 1), OUT), (at + 0.5, 0, (0, 0.2), None))]
        wave = self.motion.track(lambda v: f"opacity:{num(v[0])};{scale(v[1])}", (0, 0.2), waves)
        ripple = f'<circle class="{wave}" r="26" fill="{LIGHT}" fill-opacity=".35" stroke="{LIGHT}" stroke-width="2"/>'
        return group(f"{moving} live", ripple, group(pressed, CURSOR))
