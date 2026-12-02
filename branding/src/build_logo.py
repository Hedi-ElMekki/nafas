"""
Génère les fichiers SVG du logo Nafas (symbole, logotypes, icône d'application).

Le texte (« nafas », « نفس ») est converti en tracés vectoriels à partir de la
police Readex Pro : les SVG s'affichent donc correctement même sur une machine
où la police n'est pas installée.

Usage : python build_logo.py   (nécessite fonttools et uharfbuzz)
"""
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "fonts" / "ReadexPro-Variable.ttf"
OUT = ROOT / "logo"

# Couleurs de la charte (voir tokens.css)
FORET = "#16302B"
SAUGE = "#3F6F62"
MENTHE = "#CFE8DC"
LIN = "#F7F5F0"


def text_path(text, weight, size, x, baseline, direction="ltr", tracking=0):
    """Met en forme `text` avec HarfBuzz (indispensable pour l'arabe) et renvoie
    (données de tracé SVG, largeur) à la taille `size` en unités SVG."""
    blob = hb.Blob.from_file_path(str(FONT))
    face = hb.Face(blob)
    font = hb.Font(face)
    font.set_variations({"wght": weight, "HEXP": 0})
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.direction = direction
    hb.shape(font, buf, {"kern": True, "liga": True})

    tt = TTFont(FONT)
    inst = instantiateVariableFont(tt, {"wght": weight, "HEXP": 0})
    glyf = inst.getGlyphSet()
    order = inst.getGlyphOrder()
    upem = inst["head"].unitsPerEm
    scale = size / upem

    pen = SVGPathPen(glyf)
    cursor = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        gx = x + (cursor + pos.x_offset) * scale
        gy = baseline - pos.y_offset * scale
        glyf[name].draw(TransformPen(pen, (scale, 0, 0, -scale, gx, gy)))
        cursor += pos.x_advance + tracking
    return pen.getCommands(), cursor * scale


def mark(color, dot_color=None, halo=False):
    """Le symbole : un « ن » (noun, initiale de نفس) qui se lit aussi comme une
    personne bras ouverts qui inspire. Grille 100 × 100."""
    dot_color = dot_color or color
    halo_svg = (
        f'<circle cx="50" cy="24" r="16" fill="none" stroke="{dot_color}" '
        f'stroke-width="2" opacity=".35"/>' if halo else ""
    )
    return (
        f'{halo_svg}'
        f'<path d="M18 46a32 32 0 0 0 64 0" fill="none" stroke="{color}" '
        f'stroke-width="13" stroke-linecap="round"/>'
        f'<circle cx="50" cy="24" r="9" fill="{dot_color}"/>'
    )


def svg(w, h, body, bg=None):
    rect = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}">{rect}{body}</svg>\n')


def lockup(ink, dot, arabic=False):
    """Logotype horizontal : symbole + « nafas » (+ « نفس » en option)."""
    word, ww = text_path("nafas", 400, 66, 116, 88, tracking=-10)
    body = f'<g transform="translate(0 6)">{mark(ink, dot)}</g>'
    body += f'<path d="{word}" fill="{ink}"/>'
    w = 118 + ww + 8
    if arabic:
        # Le mot arabe est placé après un filet vertical
        ar_x = w + 26
        ar, aw = text_path("نفس", 400, 54, ar_x, 84, direction="rtl")
        body += (f'<rect x="{w + 6}" y="40" width="2.5" height="50" rx="1.25" '
                 f'fill="{ink}" opacity=".25"/>')
        body += f'<path d="{ar}" fill="{ink}"/>'
        w = ar_x + aw + 8
    return svg(round(w), 112, body)


def app_icon(size=512):
    """Icône d'application : symbole forêt sur carré menthe arrondi."""
    r = size * 0.225
    s = size * 0.62 / 100
    off = (size - 100 * s) / 2
    return svg(size, size,
               f'<rect width="{size}" height="{size}" rx="{r}" fill="{MENTHE}"/>'
               f'<g transform="translate({off} {off + size * .03}) scale({s})">'
               f'{mark(FORET, SAUGE)}</g>')


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    files = {
        "nafas-symbole.svg": svg(100, 100, mark(FORET, SAUGE)),
        "nafas-symbole-blanc.svg": svg(100, 100, mark("#FFFFFF")),
        "nafas-symbole-halo.svg": svg(100, 100, mark(FORET, SAUGE, halo=True)),
        "nafas-logo.svg": lockup(FORET, SAUGE),
        "nafas-logo-blanc.svg": lockup("#FFFFFF", MENTHE),
        "nafas-logo-bilingue.svg": lockup(FORET, SAUGE, arabic=True),
        "nafas-logo-bilingue-blanc.svg": lockup("#FFFFFF", MENTHE, arabic=True),
        "nafas-icone-app.svg": app_icon(),
    }
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print("écrit", OUT / name)
