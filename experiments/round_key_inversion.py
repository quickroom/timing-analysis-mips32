"""Recover AES-128 master key and all round keys from one provided round key.

Run: python3 experiments/round_key_inversion.py
This tests AES key-schedule algebra using the labeled training files. It does
not recover a key from timing measurements.
"""

import csv
import subprocess
from pathlib import Path

from common import ROOT, SBOX, load_dataset


def xor_words(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right))


def transform(word: bytes, round_index: int) -> bytes:
    rotated = word[1:] + word[:1]
    substituted = bytes(SBOX[byte] for byte in rotated)
    rcon = 1
    for _ in range(round_index - 1):
        rcon = ((rcon << 1) ^ (0x1B if rcon & 0x80 else 0)) & 0xFF
    return bytes([substituted[0] ^ rcon, *substituted[1:]])


def recover_schedule(round_key: bytes, round_index: int) -> list[bytes]:
    if len(round_key) != 16 or not 0 <= round_index <= 10:
        raise ValueError("Expected a 16-byte AES-128 round key and round 0..10")
    words: list[bytes | None] = [None] * 44
    start = 4 * round_index
    words[start:start + 4] = [round_key[i:i + 4] for i in range(0, 16, 4)]
    for index in range(start + 3, 3, -1):
        previous = words[index - 1]
        current = words[index]
        assert previous is not None and current is not None
        words[index - 4] = xor_words(current, transform(previous, index // 4)
                                     if index % 4 == 0 else previous)
    for index in range(start + 4, 44):
        previous = words[index - 1]
        back = words[index - 4]
        assert previous is not None and back is not None
        words[index] = xor_words(back, transform(previous, index // 4)
                                 if index % 4 == 0 else previous)
    assert all(word is not None for word in words)
    return [b"".join(words[i:i + 4]) for i in range(0, 44, 4)]  # type: ignore[arg-type]


def main() -> None:
    rows = []
    for name in ("t00", "t01"):
        data = load_dataset(ROOT / f"{name}.tar.gz")
        expected = [bytes.fromhex(data[f"k{round_index}"]) for round_index in range(11)]
        master = bytes.fromhex(data["k"])
        pairs = [(trace["pt"], trace["ct"]) for trace in data["traces"][:16]]
        del data
        recovered_from_last = recover_schedule(expected[10], 10)[0]
        aes_matches = 0
        for plaintext, ciphertext in pairs:
            computed = subprocess.run(
                ["openssl", "enc", "-aes-128-ecb", "-e", "-K",
                 recovered_from_last.hex(), "-nopad", "-nosalt"],
                input=bytes.fromhex(plaintext), capture_output=True, check=True,
            ).stdout.hex()
            aes_matches += int(computed == ciphertext)
        for source_round in range(11):
            recovered = recover_schedule(expected[source_round], source_round)
            matches = sum(a == b for a, b in zip(recovered, expected))
            master_match = recovered[0] == master
            rows.append([name, source_round, recovered[0].hex(), int(master_match),
                         matches, aes_matches])
            print(name, f"from k{source_round}",
                  f"master_match={master_match}", f"round_keys_match={matches}/11",
                  f"AES={aes_matches}/16")
    output = Path(__file__).with_name("round_key_inversion_results.csv")
    with output.open("w", newline="") as source:
        writer = csv.writer(source)
        writer.writerow(["dataset", "source_round", "recovered_master_key_hex",
                         "matches_labeled_master", "matching_round_keys_of_11",
                         "aes_pairs_matched_of_16"])
        writer.writerows(rows)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
