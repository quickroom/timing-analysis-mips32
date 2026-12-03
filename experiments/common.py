"""Shared helpers for the standalone experiment scripts."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from load_data import load_dataset  # noqa: E402


def gf_mul(a: int, b: int) -> int:
    result = 0
    for _ in range(8):
        if b & 1:
            result ^= a
        a = ((a << 1) ^ (0x1B if a & 0x80 else 0)) & 0xFF
        b >>= 1
    return result


def gf_pow(value: int, exponent: int) -> int:
    result = 1
    while exponent:
        if exponent & 1:
            result = gf_mul(result, value)
        value = gf_mul(value, value)
        exponent >>= 1
    return result


def aes_sbox(value: int) -> int:
    x = gf_pow(value, 254) if value else 0
    return (x ^ ((x << 1 | x >> 7) & 255) ^ ((x << 2 | x >> 6) & 255)
            ^ ((x << 3 | x >> 5) & 255) ^ ((x << 4 | x >> 4) & 255) ^ 0x63)


SBOX = [aes_sbox(value) for value in range(256)]
INVERSE_SBOX = [0] * 256
for index, value in enumerate(SBOX):
    INVERSE_SBOX[value] = index
assert SBOX[0] == 0x63 and SBOX[0x53] == 0xED
