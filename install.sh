#!/bin/bash
# ============================================================
#  FatturaFlow — Script di installazione automatica macOS
# ============================================================
set -e

echo ""
echo "╔══════════════════════════════════════╗"
echo "║   FatturaFlow — Installazione        ║"
echo "╚══════════════════════════════════════╝"
echo ""

# Verifica Python
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 non trovato. Installalo da https://python.org"
    exit 1
fi

PYTHON=$(command -v python3)
echo "✅ Python: $($PYTHON --version)"

# Crea ambiente virtuale
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV" ]; then
    echo "🔧 Creazione ambiente virtuale..."
    $PYTHON -m venv "$VENV"
fi

source "$VENV/bin/activate"

echo "📦 Installazione dipendenze..."
pip install --upgrade pip -q
pip install -r "$SCRIPT_DIR/requirements.txt" -q

echo ""
echo "✅ Installazione completata!"
echo ""
echo "▶️  Per avviare FatturaFlow:"
echo "   source $VENV/bin/activate"
echo "   python $SCRIPT_DIR/main.py"
echo ""

# Crea script di avvio
LAUNCHER="$SCRIPT_DIR/avvia_fatturaflow.sh"
cat > "$LAUNCHER" << EOF
#!/bin/bash
source "$VENV/bin/activate"
python "$SCRIPT_DIR/main.py"
EOF
chmod +x "$LAUNCHER"

echo "📌 Script di avvio creato: avvia_fatturaflow.sh"
echo ""
