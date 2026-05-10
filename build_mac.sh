#!/bin/bash
# ============================================================
#  FatturaFlow — Build .app per macOS con PyInstaller
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   FatturaFlow — Build macOS .app     ║"
echo "╚══════════════════════════════════════╝"
echo ""

if [ ! -d "$VENV" ]; then
    echo "❌ Ambiente virtuale non trovato. Esegui prima install.sh"
    exit 1
fi

source "$VENV/bin/activate"

echo "📦 Installazione PyInstaller..."
pip install pyinstaller -q

echo "🔨 Build in corso..."

cd "$SCRIPT_DIR"

pyinstaller \
    --name "FatturaFlow" \
    --windowed \
    --onedir \
    --clean \
    --noconfirm \
    --add-data "database:database" \
    --add-data "models:models" \
    --add-data "pdf:pdf" \
    --add-data "ai:ai" \
    --add-data "ui:ui" \
    --add-data "assets:assets" \
    --hidden-import "customtkinter" \
    --hidden-import "PIL" \
    --hidden-import "PIL._tkinter_finder" \
    --hidden-import "reportlab" \
    --hidden-import "reportlab.graphics" \
    --hidden-import "matplotlib" \
    --hidden-import "matplotlib.backends.backend_tkagg" \
    --hidden-import "openai" \
    --collect-all "customtkinter" \
    --collect-all "matplotlib" \
    main.py

echo ""
echo "✅ Build completato!"
echo "📁 App disponibile in: $SCRIPT_DIR/dist/FatturaFlow.app"
echo ""
echo "Puoi trascinarla nella cartella Applicazioni."
echo ""
