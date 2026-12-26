"""Upload security validation: allowlist, magic bytes, path traversal, zip-bomb defense."""
from __future__ import annotations

import io
import os
import re
import uuid
import zipfile
from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".rtf", ".png", ".jpg", ".jpeg"}
ALLOWED_JD_EXTENSIONS = {".pdf", ".docx", ".txt", ".rtf"}

# Safe filename regex
_UNSAFE_FILENAME = re.compile(r"[^A-Za-z0-9._\- ]+")

# Zip-bomb thresholds for DOCX (OOXML zip archives)
MAX_ZIP_ENTRIES = 500
MAX_ZIP_UNCOMPRESSED_BYTES = 80 * 1024 * 1024  # 80 MB
MAX_ZIP_COMPRESSION_RATIO = 100.0


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format checks."""


def sanitize_display_filename(filename: str) -> str:
    """Return a clean display name stripped of path components and control chars."""
    base = os.path.basename(filename or "resume.txt")
    # Strip traversal tokens
    base = base.replace("..", "").replace("/", "").replace("\\", "").strip()
    base = _UNSAFE_FILENAME.sub("_", base)
    if not base or base in {".", ".."}:
        return "document.txt"
    return base[:180]


def safe_resolve_within(base_dir: Path, target_path: Path) -> Path:
    """Prevent path traversal by ensuring target_path resolves strictly inside base_dir."""
    base = base_dir.resolve()
    resolved = target_path.resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise FileValidationError("Invalid path outside allowed storage directory.") from exc
    return resolved


def validate_file_upload(
    filename: str,
    content: bytes,
    max_bytes: int,
    allowed_exts: set[str] | None = None,
) -> tuple[str, str]:
    """Validate uploaded bytes and return (clean_display_name, lowercase_extension)."""
    if not content:
        raise FileValidationError("Uploaded file is empty.")
    if len(content) > max_bytes:
        mb = max_bytes // (1024 * 1024)
        raise FileValidationError(f"File exceeds maximum allowed size of {mb} MB.")

    exts = allowed_exts or ALLOWED_EXTENSIONS
    clean_name = sanitize_display_filename(filename)
    ext = Path(clean_name).suffix.lower()

    if ext not in exts:
        allowed_str = ", ".join(sorted(exts))
        raise FileValidationError(f"Unsupported file type '{ext or 'none'}'. Allowed: {allowed_str}.")

    # Block obvious executable / script payloads disguised by extension
    head = content[:16]
    if head.startswith((b"MZ", b"\x7fELF", b"\xca\xfe\xba\xbe", b"#!/")):
        raise FileValidationError("Executable or script files are not permitted.")

    # Format-specific magic byte checks
    if ext == ".pdf":
        if not content.lstrip()[:8].startswith(b"%PDF-"):
            raise FileValidationError("Invalid PDF file signature.")
    elif ext == ".docx":
        if not content[:4] == b"PK\x03\x04":
            raise FileValidationError("Invalid DOCX archive signature.")
        _check_zip_safety(content)
    elif ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise FileValidationError("Invalid PNG image signature.")
    elif ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            raise FileValidationError("Invalid JPEG image signature.")
    elif ext == ".rtf":
        if not content.lstrip()[:6].lower().startswith(b"{\\rtf"):
            raise FileValidationError("Invalid RTF file signature.")
    elif ext == ".txt":
        # Reject binary garbage containing NUL bytes
        if b"\x00" in content[:4096]:
            raise FileValidationError("Text file appears to contain binary data.")

    return clean_name, ext


def _check_zip_safety(content: bytes) -> None:
    """Inspect DOCX zip structure to guard against zip bombs and path traversal entries."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise FileValidationError("DOCX archive contains too many internal entries.")
            total_uncompressed = 0
            total_compressed = 0
            has_document_xml = False
            for info in infos:
                name = info.filename
                if name.startswith("/") or ".." in name.replace("\\", "/").split("/"):
                    raise FileValidationError("DOCX archive contains unsafe entry paths.")
                if name == "word/document.xml":
                    has_document_xml = True
                total_uncompressed += info.file_size
                total_compressed += max(info.compress_size, 1)
                if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
                    raise FileValidationError("DOCX archive exceeds safe uncompressed size limit.")
            if total_uncompressed / max(total_compressed, 1) > MAX_ZIP_COMPRESSION_RATIO:
                raise FileValidationError("DOCX archive rejected due to abnormal compression ratio.")
            if not has_document_xml:
                raise FileValidationError("ZIP archive is not a valid Word DOCX document.")
    except zipfile.BadZipFile as exc:
        raise FileValidationError("Corrupted or invalid DOCX archive.") from exc


def generate_storage_path(base_dir: Path, ext: str) -> Path:
    """Create a collision-free UUID-based storage path guaranteed inside base_dir."""
    safe_ext = ext.lower() if ext.startswith(".") else f".{ext.lower()}"
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", safe_ext):
        safe_ext = ".bin"
    candidate = base_dir / f"{uuid.uuid4().hex}{safe_ext}"
    return safe_resolve_within(base_dir, candidate)
