"""Scalar reference for a 256-value IQ4_NL row converted to Q2_K.

This handles raw rows only. It deliberately knows nothing about GGUF headers.
The signed IQ4_NL levels and block layout follow llama.cpp ggml-common.h.
"""
from struct import pack, unpack_from

LEVELS = (-127, -104, -83, -65, -49, -35, -22, -10,
          1, 13, 25, 38, 53, 69, 89, 113)


def convert_row(row):
    """Convert eight 18-byte IQ4_NL blocks into one 84-byte Q2_K block."""
    if len(row) != 144:
        raise ValueError("Expected 144 bytes")
    groups = []
    for offset in range(0, 144, 18):
        scale = unpack_from("<e", row, offset)[0]
        codes = row[offset + 2:offset + 18]
        for shift in (0, 4):
            values = [scale * LEVELS[(x >> shift) & 15] for x in codes]
            lo = max(0, -min(values))
            hi = max(0, max(values))
            # Clip large magnitudes before fitting the four reconstruction levels.
            groups.append((values, (hi + lo) * .285, lo * .855))

    out = bytearray(84)
    out[80:] = pack("<ee", max(g[1] for g in groups) / 15,
                    max(g[2] for g in groups) / 15)
    d, m = unpack_from("<ee", out, 80)
    for i, (values, step, bias) in enumerate(groups):
        a = min(15, max(1, int(step / d + .5))) if d else 1
        b = min(15, int(bias / m + .5)) if m else 0
        out[i] = a | (b << 4)
        start = 16 + (i // 8) * 32 + (i % 2) * 16
        for j, value in enumerate(values):
            q = round((value + b * m) / (a * d)) if d else 0
            out[start + j] |= max(0, min(3, q)) << (2 * ((i // 2) % 4))
    return bytes(out)
