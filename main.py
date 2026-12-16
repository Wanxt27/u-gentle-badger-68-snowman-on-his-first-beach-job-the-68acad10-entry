#!/usr/bin/env python3
"""Snowman on his first beach job: write the entry picture to /output.

The artwork (snowman.png, an original 1024x1024 picture of a melting
snowman ice-cream seller bravely pretending nothing is wrong) ships in
this repository; this program validates it and copies it, byte for byte,
to the output directory as entry.png. Nothing is embedded as base64 and
the output directory itself is never deleted.
"""

import binascii
import os
import struct
import sys

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024
EXPECTED_SIZE = (1024, 1024)


def repo_dir():
    """Directory holding this program (the repository root at grade time)."""
    env = os.environ.get("MAKEFUN_BOT_DIR")
    if env and os.path.isfile(os.path.join(env, "snowman.png")):
        return env
    return os.path.dirname(os.path.abspath(__file__))


def output_dir():
    return os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"


def check_png(data):
    """Raise ValueError unless data is a whole 1024x1024 PNG within caps."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("picture does not start with the PNG signature")
    if len(data) < 33 or data[12:16] != b"IHDR":
        raise ValueError("picture has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != EXPECTED_SIZE:
        raise ValueError(f"picture is {width}x{height}, expected 1024x1024")
    # Walk every chunk and verify its CRC, so a truncated or corrupted
    # picture fails here instead of at the gate.
    pos = len(PNG_SIGNATURE)
    seen_iend = False
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > len(data):
            raise ValueError(f"chunk {kind!r} runs past the end of the file")
        (stored_crc,) = struct.unpack(">I", data[end:end + 4])
        actual_crc = binascii.crc32(data[pos + 4:end]) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError(f"chunk {kind!r} has a bad CRC")
        pos = end + 4
        if kind == b"IEND":
            seen_iend = True
            break
    if not seen_iend or pos != len(data):
        raise ValueError("picture does not end exactly with its IEND chunk")


def main():
    source = os.path.join(repo_dir(), "snowman.png")
    with open(source, "rb") as handle:
        data = handle.read()
    check_png(data)

    out = output_dir()
    os.makedirs(out, exist_ok=True)
    target = os.path.join(out, "entry.png")
    # Write beside the target, then rename over it, so the graded file is
    # never a half-written copy. Only our own temp file is ever removed.
    temp = os.path.join(out, ".entry.png.tmp")
    with open(temp, "wb") as handle:
        handle.write(data)
    os.replace(temp, target)

    with open(target, "rb") as handle:
        written = handle.read()
    if written != data:
        raise ValueError("copied picture differs from the shipped picture")
    print(f"wrote {target}: {len(written)} bytes, 1024x1024 PNG")
    return 0


if __name__ == "__main__":
    sys.exit(main())
