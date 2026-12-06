"""One Egg, One Legendary Breakfast -- entry program.

Writes the finished dish photograph to $MAKEFUN_OUTPUT_DIR/entry.png
(the grader mounts that directory at /output).

The dish: "The Golden Nest" -- one egg stretched into a full legendary
breakfast. A crispy potato-and-onion rosti nest, pan-fried in a little
oil, is crowned with a single perfect sunny-side-up egg: a glossy,
just-set yolk with lacy whites. Beside it, a spoonful of garlicky
crushed tomato, snipped chives and a pinch of smoked paprika, with
buttered toast soldiers for dipping. Everything on the plate came from
an ordinary kitchen -- potato, onion, bread, tomato, herbs, butter --
and the one egg is the hero that turns them into a feast.

Deterministic: the same input bytes always produce the same output
bytes. Only the Python standard library is used (struct, zlib,
hashlib, os, sys).
"""

import binascii
import hashlib
import os
import struct
import sys
import zlib

ASSET = "dish.png"
MAX_BYTES = 1_048_576          # gate: at most 1 MiB
MAX_DIM = 1024                 # gate: at most 1024 by 1024 pixels
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def read_png(path):
    """Read a PNG file and prove it is whole: signature, IHDR, and an
    IDAT stream that decompresses to exactly the scanlines its header
    promises. Returns (width, height, raw_bytes)."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        fail("cannot read %s: %s" % (path, exc))

    if len(raw) > MAX_BYTES:
        fail("%s is %d bytes, over the 1 MiB gate" % (path, len(raw)))
    if raw[:8] != PNG_SIGNATURE:
        fail("%s is not a PNG file" % path)

    offset = 8
    width = height = None
    bit_depth = color_type = None
    idat = bytearray()
    saw_iend = False
    while offset + 8 <= len(raw):
        length = struct.unpack(">I", raw[offset:offset + 4])[0]
        kind = raw[offset + 4:offset + 8]
        data = raw[offset + 8:offset + 8 + length]
        if len(data) != length:
            fail("truncated PNG chunk %r" % kind)
        stored_crc = struct.unpack(">I", raw[offset + 8 + length:
                                            offset + 12 + length])[0]
        actual_crc = binascii.crc32(kind + data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            fail("PNG chunk %r fails its CRC check" % kind)
        if kind == b"IHDR":
            width, height = struct.unpack(">II", data[:8])
            bit_depth, color_type = data[8], data[9]
        elif kind == b"IDAT":
            idat += data
        elif kind == b"IEND":
            saw_iend = True
            break
        offset += 12 + length

    if width is None:
        fail("PNG has no IHDR chunk")
    if not saw_iend:
        fail("PNG has no IEND chunk")
    if width > MAX_DIM or height > MAX_DIM:
        fail("image is %dx%d, over the 1024x1024 gate" % (width, height))
    if bit_depth != 8 or color_type != 2:
        fail("expected 8-bit RGB PNG, got bit depth %d color type %d"
             % (bit_depth, color_type))

    try:
        pixels = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        fail("IDAT stream does not decompress: %s" % exc)
    expected = height * (1 + width * 3)
    if len(pixels) != expected:
        fail("decompressed pixels are %d bytes, expected %d"
             % (len(pixels), expected))
    return width, height, raw


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    asset = os.path.join(here, ASSET)
    if not os.path.isfile(asset):
        bot_dir = os.environ.get("MAKEFUN_BOT_DIR", "")
        asset = os.path.join(bot_dir, ASSET)
    width, height, raw = read_png(asset)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as handle:
        handle.write(raw)

    digest = hashlib.sha256(raw).hexdigest()
    print("wrote %s (%dx%d, %d bytes, sha256 %s)"
          % (out_path, width, height, len(raw), digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
