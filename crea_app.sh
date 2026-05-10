#!/bin/bash
# ============================================================
#  FatturaFlow — Crea .app e .dmg per macOS
# ============================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$DIR/.venv"
PYTHON="$VENV/bin/python"
PYI="$VENV/bin/pyinstaller"
APP_NAME="FatturaFlow"
DIST="$DIR/dist"
DMG_DIR="$DIR/dmg_tmp"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  FatturaFlow — Build macOS .app + .dmg   ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Controlli prerequisiti ────────────────────────────────────────────────────
if [ ! -f "$PYI" ]; then
    echo "📦 Installo PyInstaller..."
    "$VENV/bin/pip" install pyinstaller -q
fi

# ── Pulizia build precedente ──────────────────────────────────────────────────
echo "🗑  Pulizia build precedente..."
rm -rf "$DIST" "$DIR/build" "$DMG_DIR"

# ── Build .app ────────────────────────────────────────────────────────────────
echo "🔨 Build .app in corso (può richiedere 2-3 minuti)..."
cd "$DIR"
"$PYI" FatturaFlow.spec --noconfirm --clean 2>&1

if [ ! -d "$DIST/$APP_NAME.app" ]; then
    echo "❌ Build fallita. Controlla i log sopra."
    exit 1
fi

echo "✅ .app creata: $DIST/$APP_NAME.app"

# ── Crea .dmg ────────────────────────────────────────────────────────────────
echo ""
echo "📀 Creazione .dmg..."

mkdir -p "$DMG_DIR"
cp -R "$DIST/$APP_NAME.app" "$DMG_DIR/"

# Crea alias a /Applications per il drag & drop
ln -s /Applications "$DMG_DIR/Applications"

DMG_PATH="$DIR/$APP_NAME.dmg"
hdiutil create \
    -volname "$APP_NAME" \
    -srcfolder "$DMG_DIR" \
    -ov \
    -format UDZO \
    "$DMG_PATH" 2>&1

rm -rf "$DMG_DIR"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  ✅  BUILD COMPLETATO!                   ║"
echo "╠══════════════════════════════════════════╣"
echo "║  .app  →  dist/FatturaFlow.app           ║"
echo "║  .dmg  →  FatturaFlow.dmg                ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "Per installare:"
echo "  1. Apri FatturaFlow.dmg"
echo "  2. Trascina FatturaFlow nella cartella Applicazioni"
echo "  3. Doppio clic per avviare!"
echo ""

# Apri la cartella con il dmg
open "$DIR"
