"""
Génère la mascotte de Nafas, « Galet », en SVG, dans ses quatre états.

Galet est un galet doux (calme, ancrage) surmonté du point du logo :
le souffle. Le même dessin sert d'avatar au chatbot dans l'application.

Usage : python build_mascotte.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "mascotte"

FORET = "#16302B"
SAUGE = "#3F6F62"

# Corps : galet légèrement asymétrique (grille 200 × 200)
CORPS = ("M100 44C148 44 178 74 177 114C176 154 144 178 100 178"
         "C55 178 23 155 23 113C23 73 54 44 100 44Z")

# Visages : (yeux, bouche) en tracés de trait
VISAGES = {
    # yeux fermés et sourire : état par défaut, apaisé
    "calme": ("M66 108q10 9 20 0M114 108q10 9 20 0", "M84 130q16 13 32 0"),
    # yeux ouverts : le chatbot écoute / répond
    "ecoute": (None, "M88 131q12 9 24 0"),
    # yeux fermés, bouche plate : il comprend que c'est difficile
    "pensif": ("M66 110q10 6 20 0M114 110q10 6 20 0", "M88 133h24"),
    # yeux plissés de joie et grand sourire : encouragement
    "content": ("M66 112q10-11 20 0M114 112q10-11 20 0",
                "M80 127q20 20 40 0"),
}


def galet(etat):
    yeux, bouche = VISAGES[etat]
    if yeux:
        yeux_svg = (f'<path d="{yeux}" fill="none" stroke="{FORET}" '
                    f'stroke-width="6" stroke-linecap="round"/>')
    else:
        yeux_svg = (f'<circle cx="76" cy="107" r="6.5" fill="{FORET}"/>'
                    f'<circle cx="124" cy="107" r="6.5" fill="{FORET}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="200" height="200">
  <defs>
    <radialGradient id="g" cx="40%" cy="32%" r="75%">
      <stop offset="0" stop-color="#E6F4EC"/>
      <stop offset=".55" stop-color="#CFE8DC"/>
      <stop offset="1" stop-color="#A9D3C0"/>
    </radialGradient>
    <filter id="flou" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="9"/>
    </filter>
  </defs>
  <!-- halo doux autour du corps -->
  <path d="{CORPS}" fill="#CFE8DC" opacity=".7" filter="url(#flou)"/>
  <path d="{CORPS}" fill="url(#g)"/>
  <!-- le souffle : le point du logo -->
  <circle cx="100" cy="20" r="9" fill="{SAUGE}"/>
  {yeux_svg}
  <path d="{bouche}" fill="none" stroke="{FORET}" stroke-width="6" stroke-linecap="round"/>
  <!-- reflet -->
  <ellipse cx="68" cy="72" rx="16" ry="8" fill="#fff" opacity=".45" transform="rotate(-25 68 72)"/>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for etat in VISAGES:
        f = OUT / f"galet-{etat}.svg"
        f.write_text(galet(etat), encoding="utf-8")
        print("écrit", f)
