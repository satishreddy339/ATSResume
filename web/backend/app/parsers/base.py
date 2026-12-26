"""Shared helpers and constants for document parsers."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models.schemas import DocumentMetadata

STANDARD_FONTS = {
    "arial", "calibri", "cambria", "georgia", "helvetica", "times new roman",
    "times", "verdana", "garamond", "tahoma", "trebuchet ms", "lato",
    "roboto", "open sans", "source sans pro", "inter", "dejavu sans",
    "liberation sans", "liberation serif", "courier new", "consolas",
    "aptos", "segoe ui", "noto sans",
}

STANDARD_BULLETS = {"•", "-", "*", "–", "—", "·"}
UNUSUAL_BULLET_RE = re.compile(r"^\s*([▪▸►➤➢✓✔★☆◆◇■□●○◉◎→⇒►❖✦✧])\s+", re.MULTILINE)


@dataclass
class RawParseResult:
    text: str
    metadata: DocumentMetadata
    lines: list[str] = field(default_factory=list)


def detect_unusual_bullets(text: str) -> list[str]:
    found = sorted({m.group(1) for m in UNUSUAL_BULLET_RE.finditer(text)})
    return found


def normalize_font_name(name: str) -> str:
    n = (name or "").strip().lower()
    # Strip PDF subset prefix like ABCDEF+Calibri-Bold
    if "+" in n:
        n = n.split("+", 1)[1]
    n = re.sub(r"[-_](bold|italic|regular|medium|light|semibold|obl|oblique|mt|psmt).*$", "", n)
    return n.strip()


def is_standard_font(name: str) -> bool:
    norm = normalize_font_name(name)
    if not norm:
        return True
    return any(sf in norm for sf in STANDARD_FONTS)


def detect_skill_bars_hint(text: str) -> bool:
    """Detect Unicode progress bars / star ratings often used instead of text proficiency."""
    return bool(re.search(r"[█▓▒░■□●○★☆]{3,}", text))


def clean_extracted_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove zero-width characters & BOM
    text = re.sub(r"[\ufeff\u200b\u200c\u200d]", "", text)
    # Collapse 3+ blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
