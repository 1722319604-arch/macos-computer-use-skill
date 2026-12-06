# macOS Hybrid Computer Use Skill

A lightweight, **hybrid macOS desktop GUI automation skill** (`SKILL.md` + 2 Python scripts) powered by native macOS controls and the **Google Gemini Computer Use API**.

Instead of burning 5–15 slow cloud vision round-trips on every click or keystroke, this skill uses a **Fast Path → Vision Fallback** strategy:
- **Fast Path (~0.1–0.5s)**: App switching (`open -a`), AppleScript (`System Events`), Unicode/Chinese clipboard paste (`pbcopy`/`pbpaste`), and native keyboard shortcuts.
- **Single-Turn Vision Fallback (~4–8s)**: On-demand single-shot **Gemini Computer Use** (`gemini-3.5-flash-lite`) to visually locate and click UI buttons that have no keyboard shortcut, or inspect screen state.
- **Multi-Turn Autonomous Loop**: Full screenshot-driven Gemini Computer Use loop when exploring unfamiliar desktop UIs.

---

## Real-World Speed Comparison

| Approach | Task | Latency |
| :--- | :--- | :--- |
| Pure Vision Computer Use Loop | Open Calculator → clear → `123 * 456` → read display | ~50s (5 cloud turns) |
| **Hybrid Fast Path** | Activate Calculator → clear → `789 * 654` → copy result | **0.52s** (~100x faster) |
| **Hybrid Multi-App + Vision Click** | 3 live Calculator ops → open TextEdit → paste Chinese report → Gemini Vision clicks Bold (`B`) button | **11.48s** total |

---

## Requirements

- **macOS** (Apple Silicon or Intel)
- **Python 3.10+** (or [`uv`](https://docs.astral.sh/uv/) — recommended)
- A **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey) (free tier works with `gemini-3.5-flash-lite`)
- macOS Permissions (**System Settings → Privacy & Security**):
  1. **Screen & System Audio Recording** (for `screencapture`)
  2. **Accessibility** (for `pyautogui` / `System Events`)

---

## Quick Install (as an Antigravity / Coding Agent Skill)

```bash
git clone https://github.com/1722319604-arch/macos-computer-use-skill.git \
  ~/.gemini/config/skills/macos-computer-use

cd ~/.gemini/config/skills/macos-computer-use
chmod +x install.sh && ./install.sh
```

Then edit `~/.gemini/config/skills/macos-computer-use/.env` and set your key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Once installed in `~/.gemini/config/skills/macos-computer-use/`, Antigravity (and other `SKILL.md`-compatible coding agents) will automatically discover it in **every conversation**.

---

## CLI Usage

### 1. Fast Path Actions
```bash
PY=~/.gemini/config/skills/macos-computer-use/.venv/bin/python
CLI=~/.gemini/config/skills/macos-computer-use/scripts/hybrid_desktop.py

# Activate any macOS app
$PY $CLI activate "Calculator"

# Paste Chinese / Unicode text cleanly
$PY $CLI paste "你好，世界" --enter

# Copy current selection to stdout
$PY $CLI copy
```

### 2. Single-Turn Gemini Vision Click & Screen Read
```bash
# Visually locate a UI button via Gemini Computer Use and click it
$PY $CLI vision-click "The Bold 'B' button on the TextEdit toolbar"

# Read / inspect what is currently on screen
$PY $CLI vision-read "What error message is currently shown on screen?"
```

### 3. Full Multi-Turn Desktop Computer Use Agent
```bash
~/.gemini/config/skills/macos-computer-use/.venv/bin/python -u \
  ~/.gemini/config/skills/macos-computer-use/scripts/desktop_agent.py \
  --model gemini-3.5-flash-lite \
  --goal "Open Calculator and compute 123 * 456" \
  --max-turns 10
```

---

## Safety

- `pyautogui.FAILSAFE = True` is enabled by default — **slam your mouse to the top-left corner of the screen** to immediately abort execution.
- Never commit `.env` (already excluded in `.gitignore`).

## License

MIT
