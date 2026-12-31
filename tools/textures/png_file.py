"""Writes a picture as a PNG file with nothing but Python itself, so it also runs inside Unreal."""
import struct
import zlib


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def write(path, size, pixels):
    """A square picture. pixels: size * size tuples (red, green, blue), 0 to 1, top row first."""
    lines = bytearray()
    for row in range(size):
        lines.append(0)                                    # 0 = this row is stored as it is
        for pixel in pixels[row * size:(row + 1) * size]:
            lines.extend(min(255, max(0, int(value * 255 + 0.5))) for value in pixel)
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) + _chunk(b"IDAT", zlib.compress(bytes(lines), 6))
                     + _chunk(b"IEND", b""))