"""Image complète : fond, colonne de gauche (titre, texte défilant, avancement) et fenêtre de l'interface."""

from .outlines import Style, Typeface
from .robot import BLUE
from .screens import SLIDE, Window
from .svg import num, rounded
from .texts import Texts

WIDTH, HEIGHT = 1280, 600
# README de GitHub : 838 px de large. À cette largeur, la fenêtre tombe sur des pixels entiers et ses
# captures (densité 1,2) sont réduites de moitié tout juste, ou affichées telles quelles sur un écran
# haute densité : texte net dans les deux cas.
SCALE, LEFT, TOP = 0.9162, 401.72, 24.44
CORNER = 15
# Colonne de gauche : marge, haut du texte défilant et hauteur d'un de ses blocs.
MARGIN, TICKER, STEP = 48, 334, 124
WHITE, LIGHT, GREY = "#f1f5f7", "#4fc3f7", "#a9bac4"

# Icône de l'intégration (scripts/make_brand.py), dans un carré de 100.
LOGO = (
    f'<circle cx="50" cy="50" r="46" fill="{BLUE}"/><path d="M12.4 36.3A40 40 0 0 1 87.6 36.3" fill="none" stroke="#fff" stroke-width="4.5"/>'
    '<ellipse cx="50" cy="37.7" rx="13" ry="12.3" fill="#fff"/><circle cx="50" cy="37.7" r="5.9" fill="#115293"/>'
    '<path d="M28 58V80H39V58H50V80H61V58H72V80" fill="none" stroke="#fff" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>'
)
# Texte défilant : visible dans ce cadre, estompé en haut et en bas.
FRAME = f'x="{MARGIN - 4}" y="{TICKER - 8}" width="330" height="112"'
DEFINITIONS = (
    f'<mask id="t" maskUnits="userSpaceOnUse" {FRAME}><rect {FRAME} fill="url(#f)"/></mask>'
    '<linearGradient id="f" x2="0" y2="1"><stop stop-color="#000"/><stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
    '<linearGradient id="b" x2="1" y2=".35"><stop stop-color="#101418"/><stop offset=".42" stop-color="#101820"/><stop offset="1" stop-color="#0d2029"/></linearGradient>'
    f'<radialGradient id="g" cx=".86" cy="0" r=".75" gradientTransform="scale(1 1.5)"><stop stop-color="{BLUE}" stop-opacity=".27"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
)


def _title(face: Typeface, texts: Texts) -> str:
    title = Style(66, 800, -0.03)
    return (
        f'<g transform="translate({MARGIN} 58)scale(.6)">{LOGO}</g>'
        + face.outline("Dreame", title).at(MARGIN - 4, 190, WHITE)
        + face.outline("Control", title).at(MARGIN - 3, 254, WHITE)
        + face.outline(texts.subtitle, Style(27, 600, -0.012)).at(MARGIN, 295, LIGHT)
    )


def _ticker(face: Typeface, texts: Texts, window: Window, icon: str) -> str:
    """Texte de l'écran affiché ; il défile avec lui. Le premier est répété à la fin : boucle sans raccord."""
    heading, body = Style(25, 700, -0.015), Style(17.5, 450)
    icons = [icon, *(tab["icon"] for tab in window.data["tabs"][1:])]
    items = ""
    for i, (path, (title, first, second)) in enumerate(zip([*icons, icon], [*texts.items, texts.items[0]], strict=True)):
        items += (
            f'<g transform="translate({MARGIN} {TICKER + i * STEP})"><rect width="36" height="36" rx="10" fill="{BLUE}" fill-opacity=".17"/>'
            f'<path transform="translate(6 6)" fill="{LIGHT}" d="{path}"/>'
            f"{face.outline(title, heading).at(48, 27, WHITE)}{face.outline(first, body).at(0, 65, GREY)}{face.outline(second, body).at(0, 90, GREY)}</g>"
        )
    turns = [(start, window.slide, i + 1, SLIDE) for i, start in enumerate(window.slides)]
    rolling = window.motion.track(lambda i: f"transform:translateY({num(-i * STEP)}px)", 0, turns)
    return f'<g class="live" mask="url(#t)"><g class="{rolling}">{items}</g></g>'


def _still(face: Typeface, texts: Texts) -> str:
    """Résumé fixe, à la place du texte défilant quand le système demande moins d'animations."""
    lines = (face.outline(line, Style(21, 450, -0.005)).at(MARGIN, 360 + 33 * i, "#c3d0d7") for i, line in enumerate(texts.still))
    return f'<g class="still">{"".join(lines)}</g>'


def _progress(window: Window) -> str:
    """Six traits qui se remplissent, un par écran."""
    motion, slides, half = window.motion, window.slides, window.slide / 2
    tracks = fills = ""
    for i, end in enumerate(slides):
        x = MARGIN + i * 52
        start = slides[i - 1] + half if i else 0
        stop = end if i == len(slides) - 1 else end + half
        # Avancée lente : cinq pas par seconde suffisent.
        filling = motion.track(lambda part: f"transform:scaleX({num(part)})", 0, [(start, stop - start, 1, None)], fps=5)
        bar = 'width="44" height="4" rx="2"'
        tracks += f'<rect x="{x}" y="452" {bar} fill="#fff" fill-opacity=".16"/>'
        fills += f'<g transform="translate({x} 452)"><rect class="{filling}" {bar} fill="{BLUE}"/></g>'
    clearing = motion.track(lambda opacity: f"opacity:{num(opacity)}", 1, [(motion.total - 0.3, 0.25, 0, None)])
    return f'<g class="live">{tracks}<g class="{clearing}">{fills}</g></g>'


def _chips(face: Typeface, texts: Texts) -> str:
    out, x = "", MARGIN
    for i, chip in enumerate(texts.chips):
        text = face.outline(chip, Style(18, 650))
        width, edge = text.width + 36, i
        style = f'fill="none" stroke="{LIGHT}" stroke-width="2"' if i else f'fill="{BLUE}"'
        out += f'<rect x="{num(x + edge)}" y="{486 + edge}" width="{num(width - 2 * edge)}" height="{40 - 2 * edge}" rx="{20 - edge}" {style}/>'
        out += text.at(x + 18, 512.4, LIGHT if i else "#fff")
        x += width + 12
    return out


def _backdrop(window: Window, height: int, corner: float) -> str:
    """Fond et ombre de la fenêtre, évidés sous elle : rien n'est peint deux fois."""
    w, h = window.width * SCALE, window.height * SCALE
    hole = rounded(LEFT + 2, TOP + 2, w - 4, h - 4, CORNER * SCALE - 2)
    canvas = rounded(0, (HEIGHT - height) / 2, WIDTH, height, corner) + hole
    shade = "".join(f'<path d="{rounded(LEFT - s, TOP - s + 10, w + 2 * s, h + 2 * s, CORNER + s - 1)}{hole}"/>' for s in (2, 6, 11, 17, 24))
    return (
        f'<g fill-rule="evenodd"><path fill="url(#b)" d="{canvas}"/><path fill="url(#g)" d="{canvas}"/>'
        f'<g fill-opacity=".07">{shade}</g></g>'
    )


def _window(window: Window) -> str:
    w, h = window.width, window.height
    return (
        f'<g transform="translate({LEFT} {TOP})scale({SCALE})"><clipPath id="w"><rect width="{w}" height="{h}" rx="{CORNER}"/></clipPath>'
        f'<g clip-path="url(#w)"><rect width="{w}" height="{h}" fill="#111"/>{window.content()}</g>'
        f'<rect x=".6" y=".6" width="{w - 1.2}" height="{h - 1.2}" rx="{CORNER}" fill="none" stroke="#8fd3f5" stroke-opacity=".3" stroke-width="1.2"/></g>'
    )


def build(window: Window, face: Typeface, texts: Texts, *, height: int = HEIGHT, corner: float = 18) -> str:
    """SVG complet ; `height` plus grande et `corner` nul : image pleine, pour un aperçu fixe."""
    left = "".join((
        _title(face, texts), _ticker(face, texts, window, window.data["icon"]), _still(face, texts), _progress(window), _chips(face, texts),
    ))  # fmt: skip
    border = f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="{corner - 0.5}" fill="none" stroke="#fff" stroke-opacity=".09"/>' if corner else ""
    picture = _backdrop(window, height, corner) + left + _window(window) + border
    css = window.css() + ".still{display:none}@media (prefers-reduced-motion:reduce){*{animation:none!important}.still{display:inline}.live{display:none}}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 {(HEIGHT - height) // 2} {WIDTH} {height}" role="img" aria-label="{texts.label}">'
        f"<title>{texts.label}</title><style>{css}</style><defs>{DEFINITIONS}</defs>{picture}</svg>\n"
    )
