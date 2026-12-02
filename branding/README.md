# Identité de marque — Nafas

| Dossier / fichier | Contenu |
|---|---|
| `exports/nafas-charte.pdf` | Charte de marque complète (10 planches) |
| `exports/nafas-board.png` | Board de synthèse 3 × 3 (pour la présentation) |
| `exports/affiches/` | 3 affiches A3 (PDF vectoriel + JPG) |
| `exports/logo/` | Logos, icône d'application, favicon et mascotte en PNG |
| `logo/` | Logos sources en SVG (texte vectorisé, aucune police requise) |
| `mascotte/` | Galet, la mascotte, en SVG (4 états) |
| `tokens.css` | Couleurs, police, rayons et ombres : à réutiliser dans l'application |
| `fonts/` | Readex Pro (licence SIL OFL, voir `OFL.txt`) |
| `src/` | Sources HTML/CSS des planches et scripts de génération |

## Régénérer

```bash
python src/build_logo.py        # nécessite : pip install fonttools uharfbuzz
python src/build_mascotte.py
chromium --headless --no-pdf-header-footer --print-to-pdf=exports/nafas-charte.pdf src/charte.html
chromium --headless --no-pdf-header-footer --print-to-pdf=exports/affiches/nafas-affiches-A3.pdf src/affiches.html
chromium --headless --hide-scrollbars --window-size=1800,1350 --screenshot=exports/nafas-board.png src/board.html
```

## Inspiration

La direction (verts doux, interface calme, mascotte) s'inspire du projet « Solace » publié sur Behance
(captures dans `../inspo/`). Le nom, le symbole, la mascotte et les textes de Nafas sont originaux.
