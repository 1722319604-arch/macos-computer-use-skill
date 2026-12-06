#!/usr/bin/env python3
"""Hybrid macOS Desktop Automation: fast native macOS actions + on-demand Gemini Computer Use."""

import argparse
import base64
import io
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional, Tuple

import pyautogui
from google import genai
from PIL import Image

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05

SKILL_ROOT = Path(__file__).resolve().parent.parent


def load_env() -> None:
    """Load GEMINI_API_KEY from skill .env if not already set in environment."""
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return
    env_file = SKILL_ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


# ---------------------------------------------------------------------------
# Fast Path: Native macOS AppleScript / Clipboard (~0.05s - 0.5s)
# ---------------------------------------------------------------------------

def activate_app(app_name: str, wait: float = 0.15) -> None:
    subprocess.run(["open", "-a", app_name], check=True)
    if wait > 0:
        time.sleep(wait)


def paste_text(text: str, press_enter: bool = False) -> None:
    """Instant Unicode/Chinese-safe text input via macOS clipboard."""
    subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
    pyautogui.hotkey("command", "v")
    if press_enter:
        pyautogui.press("enter")


def copy_text(wait: float = 0.08) -> str:
    pyautogui.hotkey("command", "c")
    time.sleep(wait)
    return subprocess.check_output(["pbpaste"], text=True).strip()


def run_applescript(script: str) -> str:
    res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, check=True)
    return res.stdout.strip()


# ---------------------------------------------------------------------------
# Vision Fallback: 1-shot Gemini Computer Use / Vision (only when needed)
# ---------------------------------------------------------------------------

def capture_jpeg(max_width: int = 1024) -> Tuple[bytes, int, int]:
    screen_w, screen_h = pyautogui.size()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.run(["screencapture", "-x", tmp_path], check=True, capture_output=True)
        with Image.open(tmp_path) as img:
            scale = min(1.0, max_width / screen_w)
            target = (int(screen_w * scale), int(screen_h * scale))
            img = img.convert("RGB").resize(target, Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=72, optimize=True)
            return buf.getvalue(), screen_w, screen_h
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def vision_click(target_desc: str, model: str = "gemini-3.5-flash-lite", double: bool = False) -> Optional[Tuple[int, int]]:
    """Single-turn Gemini Computer Use call to locate a UI element and click it."""
    load_env()
    img_bytes, screen_w, screen_h = capture_jpeg()
    client = genai.Client()
    action_word = "Double-click" if double else "Click"
    prompt = f"{action_word} directly on: {target_desc}. Only perform this single action."
    interaction = client.interactions.create(
        model=model,
        input=[
            {"type": "text", "text": prompt},
            {
                "type": "image",
                "data": base64.b64encode(img_bytes).decode("utf-8"),
                "mime_type": "image/jpeg",
            },
        ],
        tools=[{"type": "computer_use", "environment": "desktop"}],
    )
    steps = getattr(interaction, "steps", None) or getattr(interaction, "outputs", None) or []
    for step in steps:
        if getattr(step, "type", None) == "function_call" and step.name in ("click", "double_click"):
            args = step.arguments or {}
            px = int(args["x"] / 1000 * screen_w)
            py = int(args["y"] / 1000 * screen_h)
            if double or step.name == "double_click":
                pyautogui.doubleClick(px, py)
            else:
                pyautogui.click(px, py)
            return (px, py)
    return None


def vision_read(question: str, model: str = "gemini-3.5-flash-lite") -> str:
    """Single-turn Gemini Vision call to inspect or read text from the current screen."""
    load_env()
    img_bytes, _, _ = capture_jpeg(max_width=1280)
    client = genai.Client()
    interaction = client.interactions.create(
        model=model,
        input=[
            {"type": "text", "text": question},
            {
                "type": "image",
                "data": base64.b64encode(img_bytes).decode("utf-8"),
                "mime_type": "image/jpeg",
            },
        ],
    )
    texts = []
    for step in getattr(interaction, "steps", None) or getattr(interaction, "outputs", None) or []:
        if getattr(step, "type", None) == "text" and getattr(step, "text", None):
            texts.append(step.text)
        elif getattr(step, "type", None) == "model_output" and getattr(step, "content", None):
            for block in step.content:
                if getattr(block, "type", None) == "text" and getattr(block, "text", None):
                    texts.append(block.text)
    return "\n".join(texts).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid macOS Desktop CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_act = sub.add_parser("activate", help="Activate a macOS app")
    p_act.add_argument("app")

    p_paste = sub.add_parser("paste", help="Paste Unicode text via clipboard")
    p_paste.add_argument("text")
    p_paste.add_argument("--enter", action="store_true")

    sub.add_parser("copy", help="Copy current selection and print it")

    p_vc = sub.add_parser("vision-click", help="Locate a UI element with Gemini Computer Use and click it")
    p_vc.add_argument("target")
    p_vc.add_argument("--double", action="store_true")
    p_vc.add_argument("--model", default="gemini-3.5-flash-lite")

    p_vr = sub.add_parser("vision-read", help="Ask Gemini Vision a question about the current screen")
    p_vr.add_argument("question")
    p_vr.add_argument("--model", default="gemini-3.5-flash-lite")

    args = parser.parse_args()
    if args.cmd == "activate":
        activate_app(args.app)
        print(f"Activated {args.app}")
    elif args.cmd == "paste":
        paste_text(args.text, press_enter=args.enter)
        print("Pasted text")
    elif args.cmd == "copy":
        print(copy_text())
    elif args.cmd == "vision-click":
        coords = vision_click(args.target, model=args.model, double=args.double)
        if coords:
            print(f"Clicked {args.target} at {coords}")
        else:
            print(f"Element not found: {args.target}", file=sys.stderr)
            sys.exit(1)
    elif args.cmd == "vision-read":
        print(vision_read(args.question, model=args.model))


if __name__ == "__main__":
    main()
