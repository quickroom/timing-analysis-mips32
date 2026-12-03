"""Recover and verify AES-128 schedules from the supplied training round keys.

This is the successful recovery path for the training files: each JSON includes
k0..k10, so any one 16-byte round key is sufficient to invert the bijective
AES-128 key schedule. The script writes the recovered master and all round keys
for both t00 and t01, then checks AES against 16 plaintext/ciphertext pairs.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.common import SBOX, load_dataset


def xor_words(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right))


def transform(word: bytes, round_index: int) -> bytes:
    rotated = word[1:] + word[:1]
    substituted = bytes(SBOX[byte] for byte in rotated)
    rcon = 1
    for _ in range(round_index - 1):
        rcon = ((rcon << 1) ^ (0x1B if rcon & 0x80 else 0)) & 0xFF
    return bytes([substituted[0] ^ rcon, *substituted[1:]])


def recover_schedule(round_key: bytes, source_round: int) -> list[bytes]:
    words: list[bytes | None] = [None] * 44
    start = source_round * 4
    words[start:start + 4] = [round_key[index:index + 4] for index in range(0, 16, 4)]
    for index in range(start + 3, 3, -1):
        previous, current = words[index - 1], words[index]
        assert previous is not None and current is not None
        words[index - 4] = xor_words(current, transform(previous, index // 4)
                                     if index % 4 == 0 else previous)
    for index in range(start + 4, 44):
        previous, back = words[index - 1], words[index - 4]
        assert previous is not None and back is not None
        words[index] = xor_words(back, transform(previous, index // 4)
                                 if index % 4 == 0 else previous)
    assert all(word is not None for word in words)
    return [b"".join(words[index:index + 4]) for index in range(0, 44, 4)]  # type: ignore[arg-type]


def encrypt(key_hex: str, plaintext_hex: str) -> str:
    return subprocess.run(
        ["openssl", "enc", "-aes-128-ecb", "-e", "-K", key_hex, "-nopad", "-nosalt"],
        input=bytes.fromhex(plaintext_hex), capture_output=True, check=True,
    ).stdout.hex()


def main() -> None:
    all_results = {}
    for name in ("t00", "t01"):
        data = load_dataset(ROOT / f"{name}.tar.gz")
        labeled = [bytes.fromhex(data[f"k{round_index}"]) for round_index in range(11)]
        pairs = [(trace["pt"], trace["ct"]) for trace in data["traces"][:16]]
        source_results = {}
        for source_round, supplied in enumerate(labeled):
            recovered = recover_schedule(supplied, source_round)
            aes_matches = sum(encrypt(recovered[0].hex(), pt) == ct for pt, ct in pairs)
            source_results[f"k{source_round}"] = {
                "recovered_master_key": recovered[0].hex(),
                "round_keys": {f"k{index}": key.hex() for index, key in enumerate(recovered)},
                "master_matches_labeled": recovered[0] == labeled[0],
                "all_round_keys_match_labeled": recovered == labeled,
                "aes_pairs_matched": aes_matches,
            }
        all_results[name] = source_results
    output = ROOT / "breakthroughs" / "recovered_training_schedules.json"
    output.write_text(json.dumps(all_results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
