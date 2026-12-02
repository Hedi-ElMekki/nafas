#!/usr/bin/env bash
# Crée l'archive .zip du code source (livrable du 11/12/2026).
#
# On utilise « git archive » : seuls les fichiers VERSIONNÉS sont inclus.
# Sont donc automatiquement exclus : .env (secrets), .venv, db.sqlite3,
# staticfiles/, __pycache__/, inspo/ et l'emploi du temps photographié.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "$(git status --porcelain)" ]; then
  echo "⚠  Des modifications ne sont pas commitées : elles NE seront PAS dans l'archive."
  echo "   Faites d'abord : git add -A && git commit -m \"...\""
  exit 1
fi

mkdir -p livrables
ARCHIVE="livrables/nafas-code-source.zip"
git archive --format=zip --prefix=nafas/ -o "$ARCHIVE" HEAD

# Vérification : aucun fichier sensible dans l'archive
if unzip -l "$ARCHIVE" | grep -E "(^|/)\.env$|db\.sqlite3|\.venv/" ; then
  echo "❌ Fichier sensible détecté dans l'archive !" ; exit 1
fi
echo "✅ $ARCHIVE créée ($(du -h "$ARCHIVE" | cut -f1), $(unzip -l "$ARCHIVE" | tail -1 | awk '{print $2}') fichiers)"
