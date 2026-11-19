"""Accept original image or UTF-8 text bytes without executing uploaded content."""

import base64
import binascii
from pathlib import Path, PurePath
import shutil
import subprocess
import tempfile
import struct
import zlib

from .common import WorkflowError, text

MAX_ASSET_BYTES = 10 * 1024 * 1024
TEXT_SUFFIXES = {".txt", ".md", ".py", ".cpp", ".c", ".h", ".hpp", ".js", ".ts", ".json", ".yaml", ".yml", ".ino", ".rs", ".java", ".css", ".html", ".tex", ".csv", ".log"}

CAD_TYPES = {".step": "model/step", ".stp": "model/step", ".stl": "model/stl",
             ".3mf": "model/3mf", ".iges": "model/iges", ".igs": "model/iges",
             ".dxf": "application/dxf", ".dwg": "application/acad"}
HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx"}


def heic_preview(content):
    """Create a browser and LaTeX compatible derivative of the primary image."""
    converter = shutil.which("sips") or shutil.which("heif-convert")
    if not converter:
        raise WorkflowError("HEIC needs sips on macOS or heif-convert on Linux.")
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "original.heic"
        target = Path(directory) / "preview.jpg"
        source.write_bytes(content)
        args = [str(source), str(target)]
        if Path(converter).name == "sips":
            args = ["-Z", "2048", "-s", "format", "jpeg", str(source), "--out", str(target)]
        try:
            subprocess.run([converter, *args], capture_output=True, check=True, timeout=20)
            image = target.read_bytes()
            _jpeg(image)
            return image
        except (OSError, subprocess.SubprocessError, WorkflowError) as exc:
            raise WorkflowError("This HEIC photo could not be opened. Try exporting it as JPEG.") from exc


def _png(data):
    offset, chunks, dimensions = 8, [], None
    while offset < len(data):
        if offset + 12 > len(data):
            raise WorkflowError("The PNG upload is incomplete.")
        size = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        stop = offset + 12 + size
        if stop > len(data):
            raise WorkflowError("The PNG upload is incomplete.")
        payload = data[offset + 8:offset + 8 + size]
        crc = struct.unpack(">I", data[offset + 8 + size:stop])[0]
        if zlib.crc32(kind + payload) & 0xffffffff != crc:
            raise WorkflowError("The PNG upload has a damaged chunk.")
        if kind == b"IHDR":
            if size != 13 or dimensions is not None:
                raise WorkflowError("The PNG upload has an invalid image header.")
            dimensions = struct.unpack(">II", payload[:8])
        chunks.append(kind)
        offset = stop
        if kind == b"IEND":
            break
    if not chunks or chunks[0] != b"IHDR" or b"IDAT" not in chunks or chunks[-1] != b"IEND" or offset != len(data):
        raise WorkflowError("The PNG upload is not a complete PNG container.")
    if not dimensions or not all(0 < n <= 20_000 for n in dimensions) or dimensions[0] * dimensions[1] > 100_000_000:
        raise WorkflowError("Use an image no larger than 20,000 pixels per side and 100 megapixels.")


def _jpeg(data):
    # Check the marker structure and dimensions; the LaTeX decoder is a further render check.
    if not data.endswith(b"\xff\xd9"):
        raise WorkflowError("The JPEG upload is incomplete.")
    offset, dimensions = 2, None
    while offset + 3 < len(data):
        if data[offset] != 0xff:
            raise WorkflowError("The JPEG upload has an invalid marker.")
        while offset < len(data) and data[offset] == 0xff:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in (0xd9, 0xda):
            break
        if marker in (0x01, *range(0xd0, 0xd8)):
            continue
        if offset + 2 > len(data):
            raise WorkflowError("The JPEG upload is incomplete.")
        length = int.from_bytes(data[offset:offset + 2], "big")
        if length < 2 or offset + length > len(data):
            raise WorkflowError("The JPEG upload is incomplete.")
        if marker in {0xc0, 0xc1, 0xc2}:
            if length < 8:
                raise WorkflowError("The JPEG upload has an invalid image header.")
            height = int.from_bytes(data[offset + 3:offset + 5], "big")
            width = int.from_bytes(data[offset + 5:offset + 7], "big")
            dimensions = width, height
        offset += length
    if not dimensions or not all(0 < n <= 20_000 for n in dimensions) or dimensions[0] * dimensions[1] > 100_000_000:
        raise WorkflowError("Use a valid JPEG no larger than 20,000 pixels per side and 100 megapixels.")


def decode_asset(data):
    filename = text(data, "filename", required=True, max_length=255)
    if "/" in filename or "\\" in filename or filename in {".", ".."}:
        raise WorkflowError("Supply a filename, without folders.")
    encoded = text(data, "content_base64", required=True, max_length=(MAX_ASSET_BYTES + 2) // 3 * 4)
    try:
        content = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise WorkflowError("The upload encoding is invalid.") from None
    if not content:
        raise WorkflowError("Choose a nonempty file.")
    if len(content) > MAX_ASSET_BYTES:
        raise WorkflowError("Files can be at most 10 MiB.", 413)
    suffix = PurePath(filename).suffix.lower()
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        _png(content)
        return filename, content, "image/png", ".png"
    if content.startswith(b"\xff\xd8\xff"):
        _jpeg(content)
        return filename, content, "image/jpeg", ".jpg"
    if suffix in {".heic", ".heif"}:
        size = int.from_bytes(content[:4], "big")
        brands = {content[8:12], *(content[i:i+4] for i in range(16, min(size, len(content)), 4))}
        if content[4:8] != b"ftyp" or not brands.intersection(HEIC_BRANDS):
            raise WorkflowError("Choose a valid HEIC photo.")
        return filename, content, "image/heic", suffix
    if suffix in CAD_TYPES:
        return filename, content, CAD_TYPES[suffix], suffix
    if suffix not in TEXT_SUFFIXES:
        raise WorkflowError("Choose a supported photo, CAD, or UTF-8 text file.")
    try:
        decoded = content.decode("utf-8")
    except UnicodeDecodeError:
        raise WorkflowError("Code/text uploads must be UTF-8.") from None
    if any(ord(char) < 32 and char not in "\n\r\t" for char in decoded):
        raise WorkflowError("The upload contains binary control bytes; choose a UTF-8 text file.")
    return filename, content, "text/plain", suffix
