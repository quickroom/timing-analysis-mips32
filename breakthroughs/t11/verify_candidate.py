"""Invert the recovered t11 final-round candidate and verify it with AES."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from breakthroughs.recover_schedule import recover_schedule  # noqa: E402
from load_data import load_dataset  # noqa: E402
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402

candidate_path = Path(__file__).with_name("t11_candidate_recovery.json")
result = json.loads(candidate_path.read_text())
k10 = bytes.fromhex(result["k10_candidate"])
schedule = recover_schedule(k10, 10)
data = load_dataset(ROOT / "t11_blind.tar.gz")
encryptor = Cipher(algorithms.AES(schedule[0]), modes.ECB()).encryptor()
plaintext = b"".join(bytes.fromhex(trace["pt"]) for trace in data["traces"])
ciphertext = encryptor.update(plaintext) + encryptor.finalize()
matches = sum(ciphertext[offset * 16:offset * 16 + 16].hex() == trace["ct"]
              for offset, trace in enumerate(data["traces"], 0))
result.update({
    "master_candidate": schedule[0].hex(),
    "round_keys": {f"k{i}": key.hex() for i, key in enumerate(schedule)},
    "aes_matches_all_traces": matches,
    "total_traces_checked": len(data["traces"]),
    "candidate_verified_all_traces": matches == len(data["traces"]),
})
candidate_path.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"master_candidate": schedule[0].hex(), "matches": matches,
                  "traces": len(data["traces"])}, indent=2))
