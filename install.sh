#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SKILL_DIR"

echo "==> Setting up macos-computer-use in $SKILL_DIR"

if command -v uv >/dev/null 2>&1; then
  uv venv --python 3.12 .venv
  uv pip install --python .venv/bin/python google-genai pyautogui pillow
else
  echo "uv not found; falling back to python3 -m venv (requires Python >= 3.10)"
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip -q
  .venv/bin/pip install google-genai pyautogui pillow
fi

chmod +x scripts/hybrid_desktop.py scripts/desktop_agent.py

if [ ! -f .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "==> Created .env from .env.example. Please add your GEMINI_API_KEY to $SKILL_DIR/.env"
fi

echo "==> Done! Remember to enable Screen Recording & Accessibility permissions for your terminal/IDE in macOS System Settings."
