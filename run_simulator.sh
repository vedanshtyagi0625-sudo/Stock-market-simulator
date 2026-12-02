#!/bin/zsh
# One-click launcher for Stock Market Portfolio Simulator in VS Code / macOS Terminal
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
    ./venv/bin/pip install -r requirements.txt
fi

echo "============================================================"
echo " QuantCrest - Stock Market Portfolio Simulator"
echo " Local URL: http://127.0.0.1:5000"
echo "============================================================"

./venv/bin/python app.py
