"""Petits outils SVG, et couleurs communes aux images du README."""

# Bleu de Home Assistant, et sa version claire pour les dessins sur fond sombre.
BLUE, LIGHT = "#03a9f4", "#4fc3f7"


def num(value: float, digits: int = 2) -> str:
    """Nombre court : arrondi, sans zéro inutile (« .5 »)."""
    text = f"{value:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text == "-0":
        return "0"
    return text.replace("0.", ".", 1) if text.startswith(("0.", "-0.")) else text


def rounded(x: float, y: float, w: float, h: float, r: float) -> str:
    """Tracé d'un rectangle aux coins arrondis."""
    if not r:
        return f"M{num(x)} {num(y)}h{num(w)}v{num(h)}h{num(-w)}Z"
    arc = f"a{num(r)} {num(r)} 0 0 1 "
    return (
        f"M{num(x + r)} {num(y)}h{num(w - 2 * r)}{arc}{num(r)} {num(r)}v{num(h - 2 * r)}{arc}{num(-r)} {num(r)}"
        f"h{num(2 * r - w)}{arc}{num(-r)} {num(-r)}v{num(2 * r - h)}{arc}{num(r)} {num(-r)}Z"
    )
