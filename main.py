# SPDX-License-Identifier: MIT
"""Emit the entry image for the Deny Everything golden retriever bounty.

Copies the bundled asset.jpg (1024x1024, caption "I was just flossing.")
byte-for-byte to entry.png in $MAKEFUN_OUTPUT_DIR (default /output).
Pure standard library, deterministic: the output is always exactly the
asset's bytes.
"""

import os
import sys

MAX_BYTES = 1024 * 1024  # 1 MiB


def main() -> int:
    os.umask(0o022)

    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "asset.jpg")
    with open(src, "rb") as f:
        data = f.read()

    if len(data) >= MAX_BYTES:
        print(f"asset.jpg is {len(data)} bytes, must be under 1 MiB", file=sys.stderr)
        return 1
    if data[:2] != b"\xff\xd8":
        print("asset.jpg is not a JPEG (missing FF D8 magic)", file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    with open(dst, "wb") as f:
        f.write(data)
    os.chmod(dst, 0o644)
    print(f"wrote {dst} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
