"""Robot et trajet animés, dessinés par-dessus les captures (comme la carte de l'interface)."""

from .motion import Motion
from .svg import num

BLUE = "#03a9f4"
ROBOT = (
    f'<circle r="11.5" fill="#1c1c1c" stroke="{BLUE}" stroke-width="2"/>'
    f'<circle r="4" fill="{BLUE}"/><path d="M6-4 10.5 0 6 4Z" fill="{BLUE}"/>'
)
# Bande nettoyée : largeur en cases de la carte (240 mm).
BAND = 4.8


def _at(keys, instant: float) -> list[float]:
    """Valeurs des images clés à un instant donné."""
    after = next(i for i, key in enumerate(keys) if key[0] >= instant)
    a, b = keys[after - 1], keys[after]
    part = (instant - a[0]) / (b[0] - a[0])
    return [p + (q - p) * part for p, q in zip(a[1:], b[1:], strict=True)]


def _looped(keys, total: float):
    """Images clés sur une boucle entière : ce qui précède l'instant 0 est joué à la fin de la boucle."""
    if keys[0][0] >= 0:
        return keys
    first, last, cut = keys[0], keys[-1], _at(keys, 0)
    # Retour au départ une fois la dernière carte sortie de l'écran.
    reset = last[0] + 0.2
    return [
        [0, *cut],
        *(key for key in keys if key[0] > 0),
        [reset, *last[1:]],
        [reset, *first[1:]],
        *([key[0] + total, *key[1:]] for key in keys if key[0] < 0),
        [total, *cut],
    ]


def _straight(points, tolerance: float = 0.3):
    """Points (instant, valeur) sans ceux que donne déjà la ligne droite entre deux autres."""
    kept = [points[0]]
    start = 0
    for end in range(2, len(points)):
        (t0, v0), (t1, v1) = points[start], points[end]
        middle = points[start + 1 : end]
        if t1 == points[end - 1][0] or any(abs(v0 + (v1 - v0) * (t - t0) / (t1 - t0) - v) > tolerance for t, v in middle):
            start = end - 1
            kept.append(points[start])
    return [*kept, points[-1]]


def live(motion: Motion, path: dict, cell: float) -> str:
    """Trajet qui s'allonge et robot au bout ; `path` : tracés et images clés, `flattening` pour la vue 3D."""
    # Deux unités de plus que le tracé : arrondis des longueurs.
    length = path["length"] + 2
    keys = _looped(path["keys"], motion.total)
    place = motion.add([(t, f"transform:translate({num(x, 1)}px,{num(y, 1)}px)", None) for t, x, y, _, _ in keys])
    turn = motion.add([(t, f"transform:rotate({num(turned, 0)}deg)", None) for t, _, _, turned, _ in keys])
    drawn = _straight([(key[0], length - key[4]) for key in keys])
    grow = motion.add([(t, f"stroke-dashoffset:{num(left, 1)}", None) for t, left in drawn])
    start, trail = f'd="{path["start"]}"', f'class="{grow}" stroke-dasharray="{num(length, 1)}" d="{path["path"]}"'
    robot, band = f'<g class="{turn}">{ROBOT}</g>', cell * BAND
    if "flattening" in path:
        robot = f'<g transform="matrix({" ".join(num(v, 3) for v in path["flattening"])} 0 0)">{robot}</g>'
        band *= 0.9
    return (
        '<g fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round">'
        f'<g opacity=".14" stroke-width="{num(band, 1)}"><path {start}/><path {trail}/></g>'
        f'<g stroke="#e1e1e1" stroke-width="1.5"><path opacity=".2" {start}/><path opacity=".45" {trail}/></g></g>'
        f'<g class="{place}">{robot}</g>'
    )
