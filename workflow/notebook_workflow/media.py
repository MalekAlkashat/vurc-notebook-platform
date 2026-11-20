"""Accept original image or UTF-8 text bytes without executing uploaded content."""

import base64
import binascii
from pathlib import Path, PurePath
from io import BytesIO
import warnings

from PIL import Image, ImageOps, ImageCms, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener(thumbnails=False)
Image.MAX_IMAGE_PIXELS = 100_000_000
import struct
import zlib

from .common import WorkflowError, text

MAX_ASSET_BYTES = 10 * 1024 * 1024
TEXT_SUFFIXES = {".txt", ".md", ".py", ".cpp", ".c", ".h", ".hpp", ".js", ".ts", ".json", ".yaml", ".yml", ".ino", ".rs", ".java", ".css", ".html", ".tex", ".csv", ".log"}

CAD_TYPES = {".step": "model/step", ".stp": "model/step", ".stl": "model/stl",
             ".3mf": "model/3mf", ".iges": "model/iges", ".igs": "model/iges",
             ".dxf": "application/dxf", ".dwg": "application/acad"}
HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx"}


PHOTO_FORMATS = {"JPEG": ("image/jpeg", ".jpg"), "PNG": ("image/png", ".png"),
                 "HEIF": ("image/heic", ".heic"), "WEBP": ("image/webp", ".webp"),
                 "AVIF": ("image/avif", ".avif"), "TIFF": ("image/tiff", ".tiff"),
                 "BMP": ("image/bmp", ".bmp"), "GIF": ("image/gif", ".gif")}
PHOTO_SUFFIXES = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".avif", ".tif", ".tiff", ".bmp", ".gif"}


def photo_preview(content, *, identify_only=False):
    """Decode a still photo to an oriented, bounded JPEG; never alter its original."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as original:
                if original.format not in PHOTO_FORMATS:
                    raise WorkflowError("Choose a supported still photo: HEIC, JPEG, PNG, WebP, AVIF, TIFF, BMP or GIF.")
                width, height = original.size
                if not all(0 < n <= 20_000 for n in (width, height)) or width * height > 100_000_000:
                    raise WorkflowError("Use an image no larger than 20,000 pixels per side and 100 megapixels.")
                if getattr(original, "n_frames", 1) != 1:
                    raise WorkflowError("Animated or multi-page images are not supported. Export the required frame as a still photo.")
                mime, suffix = PHOTO_FORMATS[original.format]
                if identify_only:
                    return mime, suffix, None
                original.load()  # Validate compressed pixels, not just a header/signature.
                image = ImageOps.exif_transpose(original)
                image.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
                alpha = image.convert("RGBA").getchannel("A") if "A" in image.getbands() or "transparency" in image.info else None
                profile = image.info.get("icc_profile")
                if profile:
                    color = image if image.mode in {"RGB", "CMYK", "LAB"} else image.convert("RGB")
                    image = ImageCms.profileToProfile(color, ImageCms.ImageCmsProfile(BytesIO(profile)), ImageCms.createProfile("sRGB"), outputMode="RGB")
                else:
                    image = image.convert("RGB")
                if alpha is not None:
                    background = Image.new("RGB", image.size, "white")
                    background.paste(image, mask=alpha)
                    image = background
                output = BytesIO()
                # No EXIF/GPS is copied to the public preview. Original metadata remains intact.
                image.save(output, "JPEG", quality=90, optimize=True)
                return mime, suffix, output.getvalue()
    except WorkflowError:
        raise
    except (OSError, ValueError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError,
            Image.DecompressionBombWarning, ImageCms.PyCMSError) as exc:
        raise WorkflowError("This photo could not be decoded safely. Export it as JPEG or PNG and try again.") from exc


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
    if suffix in PHOTO_SUFFIXES:
        mime, detected_suffix, _ = photo_preview(content, identify_only=True)
        return filename, content, mime, detected_suffix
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
