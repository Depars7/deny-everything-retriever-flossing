#!/usr/bin/env python3
"""Copy the bundled JPEG asset to the make.fun output directory as entry.png."""

import os
import shutil
import sys
from pathlib import Path

MAX_SIZE_BYTES = 1024 * 1024  # 1 MiB
JPEG_MAGIC = b"\xff\xd8"


def validate_jpeg_dimensions(path: Path, expected: int = 1024) -> None:
    """Raise ValueError unless the JPEG SOF marker declares expected x expected."""
    data = path.read_bytes()
    if data[:2] != JPEG_MAGIC:
        return  # main() reports the magic-byte error
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    offset = 2
    while offset + 1 < len(data):
        if data[offset] != 0xFF:
            raise ValueError(f"malformed JPEG: expected marker at offset {offset}")
        while offset + 1 < len(data) and data[offset + 1] == 0xFF:
            offset += 1  # skip padding bytes
        if offset + 1 >= len(data):
            break
        marker = data[offset + 1]
        if marker in (0xD9, 0xDA):  # EOI / SOS reached before any SOF
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD8:  # standalone, no length
            offset += 2
            continue
        if offset + 3 >= len(data):
            break
        segment_length = int.from_bytes(data[offset + 2:offset + 4], "big")
        if segment_length < 2:
            raise ValueError(f"malformed JPEG: bad segment length at offset {offset}")
        if marker in sof_markers:
            if segment_length < 7 or offset + 2 + segment_length > len(data):
                raise ValueError("malformed JPEG: truncated SOF segment")
            height = int.from_bytes(data[offset + 5:offset + 7], "big")
            width = int.from_bytes(data[offset + 7:offset + 9], "big")
            if (width, height) != (expected, expected):
                raise ValueError(
                    f"asset is {width}x{height}, must be {expected}x{expected}"
                )
            return
        offset += 2 + segment_length
    raise ValueError("malformed JPEG: no SOF marker found")


def main() -> int:
    os.umask(0o022)

    source = Path(__file__).resolve().parent / "asset.jpg"
    if source.is_file():
        try:
            validate_jpeg_dimensions(source)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    destination = output_dir / "entry.png"

    if not source.is_file():
        print(f"error: asset not found: {source}", file=sys.stderr)
        return 1

    size = source.stat().st_size
    if size >= MAX_SIZE_BYTES:
        print(
            f"error: asset is {size} bytes, must be < 1 MiB ({MAX_SIZE_BYTES} bytes)",
            file=sys.stderr,
        )
        return 1

    with source.open("rb") as handle:
        magic = handle.read(2)
    if magic != JPEG_MAGIC:
        print(
            f"error: asset is not a JPEG (magic bytes {magic.hex()!r}, expected ffd8)",
            file=sys.stderr,
        )
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    os.chmod(destination, 0o644)

    print(f"wrote {destination} ({size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
