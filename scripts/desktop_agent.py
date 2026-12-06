#!/usr/bin/env python3
"""Full multi-turn macOS Desktop Control Agent powered by Gemini Computer Use API."""

import argparse
import base64
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pyautogui
from google import genai
from PIL import Image

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

SKILL_ROOT = Path(__file__).resolve().parent.parent

KEY_MAP = {
    "control": "ctrl",
    "ctrl": "ctrl",
    "command": "command",
    "cmd": "command",
    "meta": "command",
    "super": "command",
    "alt": "option",
    "option": "option",
    "shift": "shift",
    "return": "enter",
    "enter": "enter",
    "escape": "esc",
    "esc": "esc",
    "backspace": "backspace",
    "delete": "delete",
    "space": "space",
    "tab": "tab",
    "arrowup": "up",
    "arrowdown": "down",
    "arrowleft": "left",
    "arrowright": "right",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
    "pageup": "pageup",
    "pagedown": "pagedown",
    "home": "home",
    "end": "end",
}


def load_env() -> None:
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
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def normalize_key(key: str) -> str:
    k = key.strip().lower()
    return KEY_MAP.get(k, k)


def denormalize(val: float, max_val: int) -> int:
    return max(0, min(max_val - 1, int(val / 1000 * max_val)))


def capture_screen_jpeg(logical_width: int, logical_height: int, max_width: int = 1280) -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        subprocess.run(["screencapture", "-x", tmp_path], check=True, capture_output=True)
        with Image.open(tmp_path) as img:
            if logical_width > max_width:
                scale = max_width / logical_width
                target_size = (max_width, int(logical_height * scale))
            else:
                target_size = (logical_width, logical_height)
            img = img.convert("RGB").resize(target_size, Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=75, optimize=True)
            return buf.getvalue()
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def type_text_macos(text: str, press_enter: bool = False) -> None:
    if text.isascii():
        pyautogui.write(text, interval=0.02)
    else:
        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
        pyautogui.hotkey("command", "v")
    if press_enter:
        pyautogui.press("enter")


def get_steps(interaction):
    if hasattr(interaction, "steps") and interaction.steps is not None:
        return interaction.steps
    if hasattr(interaction, "outputs") and interaction.outputs is not None:
        return interaction.outputs
    return []


def execute_action(fname: str, args: dict, screen_w: int, screen_h: int) -> dict:
    intent = args.get("intent", "")
    print(f"  -> Action: {fname} | args={ {k: v for k, v in args.items() if k != 'intent'} } | intent={intent}")

    if fname == "click":
        pyautogui.click(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "double_click":
        pyautogui.doubleClick(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "triple_click":
        pyautogui.tripleClick(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "right_click":
        pyautogui.rightClick(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "middle_click":
        pyautogui.middleClick(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "mouse_down":
        pyautogui.mouseDown(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "mouse_up":
        pyautogui.mouseUp(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "move":
        pyautogui.moveTo(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
    elif fname == "type":
        if "x" in args and "y" in args:
            pyautogui.click(denormalize(args["x"], screen_w), denormalize(args["y"], screen_h))
            time.sleep(0.1)
        type_text_macos(args.get("text", ""), press_enter=bool(args.get("press_enter", False)))
    elif fname == "drag_and_drop":
        sx, sy = denormalize(args["start_x"], screen_w), denormalize(args["start_y"], screen_h)
        ex, ey = denormalize(args["end_x"], screen_w), denormalize(args["end_y"], screen_h)
        pyautogui.moveTo(sx, sy)
        pyautogui.dragTo(ex, ey, duration=0.4, button="left")
    elif fname == "press_key":
        pyautogui.press(normalize_key(args["key"]))
    elif fname == "key_down":
        pyautogui.keyDown(normalize_key(args["key"]))
    elif fname == "key_up":
        pyautogui.keyUp(normalize_key(args["key"]))
    elif fname == "hotkey":
        keys = [normalize_key(k) for k in args.get("keys", [])]
        if keys:
            pyautogui.hotkey(*keys)
    elif fname == "scroll":
        x, y = denormalize(args["x"], screen_w), denormalize(args["y"], screen_h)
        direction = args.get("direction", "down").lower()
        mag = int(args.get("magnitude_in_pixels", 300))
        clicks = max(1, mag // 40)
        pyautogui.moveTo(x, y)
        if direction == "up":
            pyautogui.scroll(clicks)
        elif direction == "down":
            pyautogui.scroll(-clicks)
        elif direction == "left":
            pyautogui.hscroll(-clicks)
        elif direction == "right":
            pyautogui.hscroll(clicks)
    elif fname == "wait":
        time.sleep(float(args.get("seconds", 1)))
    elif fname == "take_screenshot":
        pass
    else:
        return {"status": "unsupported", "message": f"Unhandled action: {fname}"}

    time.sleep(0.25)
    return {"status": "ok"}


def run_agent(goal: str, model: str, max_turns: int) -> None:
    load_env()
    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("GOOGLE_API_KEY"):
        print("Error: GEMINI_API_KEY not found in environment or skill .env.", file=sys.stderr)
        sys.exit(1)

    screen_w, screen_h = pyautogui.size()
    print(f"Screen logical size: {screen_w}x{screen_h} | Model: {model}")
    print(f"Goal: {goal}\n")

    client = genai.Client()
    tools = [{"type": "computer_use", "environment": "desktop"}]

    initial_img = capture_screen_jpeg(screen_w, screen_h)
    interaction = client.interactions.create(
        model=model,
        input=[
            {"type": "text", "text": goal},
            {
                "type": "image",
                "data": base64.b64encode(initial_img).decode("utf-8"),
                "mime_type": "image/jpeg",
            },
        ],
        tools=tools,
    )

    for turn in range(1, max_turns + 1):
        print(f"--- Turn {turn} ---")
        steps = get_steps(interaction)
        function_calls = [s for s in steps if getattr(s, "type", None) == "function_call"]

        if not function_calls:
            texts = []
            for s in steps:
                stype = getattr(s, "type", None)
                if stype == "text" and getattr(s, "text", None):
                    texts.append(s.text)
                elif stype == "model_output" and getattr(s, "content", None):
                    for block in s.content:
                        if getattr(block, "type", None) == "text" and getattr(block, "text", None):
                            texts.append(block.text)
            print("Agent finished:")
            print("\n".join(texts) if texts else str(steps))
            return

        results = []
        for fc in function_calls:
            fname = fc.name
            args = fc.arguments or {}
            try:
                res = execute_action(fname, args, screen_w, screen_h)
            except Exception as exc:
                print(f"  !! Error executing {fname}: {exc}")
                res = {"error": str(exc)}
            results.append((fname, fc.id, res))

        screenshot_img = capture_screen_jpeg(screen_w, screen_h)
        screenshot_b64 = base64.b64encode(screenshot_img).decode("utf-8")

        function_responses = [
            {
                "type": "function_result",
                "name": fname,
                "call_id": call_id,
                "result": [
                    {"type": "text", "text": json.dumps(res)},
                    {"type": "image", "data": screenshot_b64, "mime_type": "image/jpeg"},
                ],
            }
            for fname, call_id, res in results
        ]

        interaction = client.interactions.create(
            model=model,
            previous_interaction_id=interaction.id,
            input=function_responses,
            tools=tools,
        )

    print(f"Reached max turns ({max_turns}) without final text response.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Gemini Computer Use macOS Desktop Agent")
    parser.add_argument("--goal", required=True, help="Task for the desktop agent")
    parser.add_argument("--model", default="gemini-3.5-flash-lite", help="Gemini model name")
    parser.add_argument("--max-turns", type=int, default=10, help="Maximum agent loop turns")
    args = parser.parse_args()
    run_agent(args.goal, args.model, args.max_turns)


if __name__ == "__main__":
    main()
