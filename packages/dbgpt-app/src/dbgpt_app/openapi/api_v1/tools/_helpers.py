"""Shared helper utilities for built-in tools."""

import os
import re
from typing import Dict, Optional, Tuple

_AUTO_DATA_MARKER_PATTERN = re.compile(
    r"###([A-Z0-9_]+)_START###\s*(.*?)\s*###\1_END###", re.DOTALL
)

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}
_SERVED_IMAGE_NAME_PATTERN = re.compile(r"^[0-9a-f]{8}_(.+)$", re.IGNORECASE)
_HTML_IMAGE_SRC_PATTERN = re.compile(
    r"""(src\s*=\s*["'])([^"']+\.(?:png|jpg|jpeg|gif|svg|webp))(["'])""",
    re.IGNORECASE,
)


def _extract_auto_data_markers(text: str) -> Tuple[str, Dict[str, str]]:
    """Extract generic marker blocks from script output text.

    Marker format:
        ###KEY_START###...###KEY_END###

    Returns:
        The text with the marker blocks removed and the extracted key/value pairs.
    """
    if not text or "###" not in text:
        return text, {}

    extracted: Dict[str, str] = {}

    def _replace(match: re.Match) -> str:
        key = match.group(1)
        value = match.group(2).strip()
        if value:
            extracted[key] = value
        return ""

    cleaned = _AUTO_DATA_MARKER_PATTERN.sub(_replace, text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, extracted


def _try_repair_truncated_code(raw_code: str) -> Optional[str]:
    """Attempt to fix code that was truncated by the LLM's token limit.

    Common symptoms: unterminated string literals, unclosed brackets/parens.
    Strategy:
      1. Remove the last (likely incomplete) logical lines.
      2. Close any remaining open brackets / parentheses.
      3. Re-compile. If it passes, return the repaired code.

    Returns:
        The repaired code, or None if repair is not possible.
    """
    lines = raw_code.split("\n")
    # Try progressively removing trailing lines (up to 10) to find a clean
    # cut-off point.
    for trim in range(1, min(11, len(lines))):
        candidate_lines = lines[: len(lines) - trim]
        if not candidate_lines:
            continue
        candidate = "\n".join(candidate_lines)

        # Close unmatched brackets/parens/braces
        open_chars = {"(": ")", "[": "]", "{": "}"}
        close_chars = set(open_chars.values())
        stack: list = []
        for ch in candidate:
            if ch in open_chars:
                stack.append(open_chars[ch])
            elif ch in close_chars:
                if stack and stack[-1] == ch:
                    stack.pop()

        if stack:
            candidate += "\n" + "".join(reversed(stack))

        try:
            compile(candidate, "<repair>", "exec")
            return candidate
        except SyntaxError:
            continue
    return None


def fix_html_image_src(html: str, static_img_dir: str) -> str:
    """Rewrite bare image references in ``html`` to their served paths.

    Generated images are persisted as ``<8 hex chars>_<original_name>`` under
    ``static_img_dir`` and served from ``/images/``. The model often references
    them as ``original_name.png`` (with or without a directory prefix), so map
    every known original name back to the served path.
    """
    name_to_served: Dict[str, str] = {}
    if os.path.isdir(static_img_dir):
        for fname in os.listdir(static_img_dir):
            ext = os.path.splitext(fname)[1].lower()
            if ext not in _IMAGE_EXTS:
                continue
            m = _SERVED_IMAGE_NAME_PATTERN.match(fname)
            if m:
                # Keep the latest (last alphabetically = most recent UUID)
                name_to_served[m.group(1).lower()] = f"/images/{fname}"

    if not name_to_served:
        return html

    def _fix_img_src(match: re.Match) -> str:
        prefix, raw_path, quote = match.group(1), match.group(2), match.group(3)
        filename = raw_path.rsplit("/", 1)[-1].lower()
        if _SERVED_IMAGE_NAME_PATTERN.match(filename):
            # Already has the UUID prefix, keep it as is
            return match.group(0)
        if filename in name_to_served:
            return f"{prefix}{name_to_served[filename]}{quote}"
        return match.group(0)

    return _HTML_IMAGE_SRC_PATTERN.sub(_fix_img_src, html)
