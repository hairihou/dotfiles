#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# ///
import json
import sys
import time
from typing import Any

BRAILLE = "⠀⡀⣀⣤⣶⣿"
FULL = len(BRAILLE) - 1
BLUE, YELLOW, RED = "\033[34m", "\033[33m", "\033[31m"
RESET = "\033[0m"
SEP = " | "
GAP = "  "
FIVE_HOURS = 5 * 3600
SEVEN_DAYS = 7 * 86400
LONG_CONTEXT = 1_000_000


def level_color(value: float, warning: float, critical: float) -> str:
    if value >= critical:
        return RED
    if value >= warning:
        return YELLOW
    return BLUE


def pace_color(
    pct: int, resets_at: int | None, window: int, warning: int, critical: int
) -> str:
    if resets_at is None:
        return level_color(pct, warning, critical)
    remaining = min(window, max(0, resets_at - time.time()))
    elapsed_pct = 100 - remaining * 100 / window
    return level_color(pct - elapsed_pct, 10, 25)


def gauge(pct: int, color: str) -> str:
    level = max(1, min(10, pct * 10 // 100))
    if level >= FULL:
        hi, lo = BRAILLE[FULL], BRAILLE[level - FULL]
    else:
        hi, lo = BRAILLE[level], ""
    value = f"{pct}%" if color == BLUE else f"{color}{pct}%{RESET}"
    return f"{color}{hi}{lo}{RESET} {value}"


def rate_limit(
    label: str,
    window: dict[str, Any] | None,
    span: int,
    warning: int,
    critical: int,
) -> str:
    if window is None:
        return ""
    pct = window.get("used_percentage")
    if pct is None:
        return f"{GAP}{label} --%"
    reset = window.get("resets_at")
    resets_at = int(reset) if reset is not None else None
    color = pace_color(int(pct), resets_at, span, warning, critical)
    return f"{GAP}{label} {gauge(int(pct), color)}"


def render(data: dict[str, Any]) -> str:
    display_name = data.get("model", {}).get("display_name") or "unknown"
    model = str(display_name).split("(")[0].strip()
    effort = data.get("effort", {}).get("level")
    ctx_size = int(data.get("context_window", {}).get("context_window_size") or 0)
    ctx_pct = int(data.get("context_window", {}).get("used_percentage") or 0)
    rate_limits = data.get("rate_limits")

    line = model
    if ctx_size >= LONG_CONTEXT:
        line += " (1M)"
    if effort:
        line += f" {effort}"
    line += f"{SEP}ctx {gauge(ctx_pct, level_color(ctx_pct, 70, 90))}"
    if rate_limits is None:
        return f"{line}{GAP}5h --%{GAP}7d --%"
    line += rate_limit("5h", rate_limits.get("five_hour"), FIVE_HOURS, 60, 80)
    line += rate_limit("7d", rate_limits.get("seven_day"), SEVEN_DAYS, 50, 70)
    return line


try:
    print(render(json.load(sys.stdin)))
except Exception:  # noqa: BLE001
    print("claude")
