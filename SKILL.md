---
name: macos-computer-use
description: >-
  Hybrid macOS desktop GUI automation combining fast native macOS controls
  (AppleScript, open, pbcopy/pbpaste, pyautogui shortcuts) with on-demand
  Gemini Computer Use API visual element clicking and screen reading.
  Use whenever the user asks to operate native macOS desktop apps (e.g.,
  Calculator, TextEdit, WeChat, Finder, Notes, Excel, Feishu, native clients),
  click buttons on screen, read desktop UI state, or automate cross-app macOS
  GUI workflows.
---

# macOS Hybrid Computer Use

Operate native macOS desktop apps fast and reliably by combining **native fast-path actions (~0.1–0.5s)** with **Gemini Computer Use visual fallback** only when you need to see the screen or locate a UI button.

## Environment

All dependencies (`google-genai`, `pyautogui`, `pillow`) and the API key (`.env`) are pre-installed under:
- Skill directory: `~/.gemini/config/skills/macos-computer-use`
- Python runtime: `~/.gemini/config/skills/macos-computer-use/.venv/bin/python`

## Golden Rule: Hybrid First (Fast Path → Vision Fallback)

Never waste 5–10 vision turns on steps that macOS can do natively in 0.1s:

1. **Fast Path (use first whenever possible)**:
   - Open / focus apps: `open -a "<AppName>"` or `hybrid_desktop.py activate "<AppName>"`
   - Open files directly in an app: `open -a TextEdit /path/to/file.rtf`
   - Paste Chinese / Unicode text: `hybrid_desktop.py paste "中文内容" --enter`
   - Copy selected text / result: `hybrid_desktop.py copy`
   - Keyboard shortcuts & menus: `osascript` (`System Events`) or `pyautogui.hotkey(...)`

2. **Single-Turn Vision Fallback (when a button has no shortcut or you need to inspect the screen)**:
   - Click a UI element visually (1 Gemini Computer Use call):
     ```bash
     ~/.gemini/config/skills/macos-computer-use/.venv/bin/python \
       ~/.gemini/config/skills/macos-computer-use/scripts/hybrid_desktop.py \
       vision-click "The Bold 'B' button on the TextEdit toolbar"
     ```
   - Read / inspect the current screen:
     ```bash
     ~/.gemini/config/skills/macos-computer-use/.venv/bin/python \
       ~/.gemini/config/skills/macos-computer-use/scripts/hybrid_desktop.py \
       vision-read "What is currently shown on the active window?"
     ```

3. **Full Multi-Turn Autonomous Loop (only for unfamiliar / exploratory UI flows)**:
   ```bash
   ~/.gemini/config/skills/macos-computer-use/.venv/bin/python -u \
     ~/.gemini/config/skills/macos-computer-use/scripts/desktop_agent.py \
     --model gemini-3.5-flash-lite \
     --goal "<clear desktop task>" \
     --max-turns 10
   ```

## Model & Latency Notes

- Default model: `gemini-3.5-flash-lite` (fast, low-latency, supports `computer_use` on free tier).
- Avoid `gemini-4-hydrogen` on free tier unless the user explicitly asks for it, as it can time out on free-tier quotas.
- Screenshots are automatically compressed to JPEG (`<= 1280px`) to minimize latency.

## Safety

- `pyautogui.FAILSAFE = True` is enabled (moving the mouse to the top-left corner immediately aborts).
- Before sending real messages, deleting files, submitting payments, or making irreversible changes in a desktop app, always ask the user for confirmation first.
