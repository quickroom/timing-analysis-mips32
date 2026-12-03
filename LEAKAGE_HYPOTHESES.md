# AES table timing leakage hypotheses

These hypotheses concern the supplied plaintext/ciphertext/timing traces. The [project FAQ](https://people.rit.edu/bbbics/622-MaG6x3Wa/) states that `t` is CPU cycles around `rijndaelEncrypt` alone, with round keys already prepared. Only encryption lookups can directly affect this measurement.

## Most directly testable: first encryption round

`rijndaelEncrypt` first computes `s0..s3 = GETU32(pt) ^ rk[0..3]`. For a 128-bit key, those first four round-key words are the original key bytes. Its first round then indexes `Te0`, `Te1`, `Te2`, and `Te3` using individual bytes of `s0..s3` ([source, lines 854–873](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c)). Thus each first-round lookup index is exactly `pt[i] XOR k[i]`, with byte positions counted from the start of the 16-byte plaintext:

| Table | Plaintext/key byte positions used as indices |
| --- | --- |
| `Te0` | 0, 4, 8, 12 |
| `Te1` | 1, 5, 9, 13 |
| `Te2` | 2, 6, 10, 14 |
| `Te3` | 3, 7, 11, 15 |

**H1 — line selection:** For each byte position `i`, timing may depend on the cache line containing `Te(i mod 4)[pt[i] XOR k[i]]`. Each table has 256 four-byte entries. The target's L1 data cache has 32-byte lines, so an aligned line holds eight entries; the predicted line is `(pt[i] XOR k[i]) >> 3` if the table starts on a line boundary. The exact boundary depends on the compiled table address. Test whether timing distributions vary with this predicted line under candidate key bytes. This is a line-level hypothesis, not a claim that one timing reveals all eight bits of a key byte. ([source, table definitions](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c); [CPU cache notes](https://people.rit.edu/bbbics/622-MaG6x3Wa/cpu.md))

**H2 — within-table line reuse:** Each of `Te0..Te3` is accessed four times in round one. If two indices for the same table fall in one cache line, the later access can reuse a line brought in by the earlier one. Timing may therefore depend on equality of line groups for pairs among positions `(0,4,8,12)`, `(1,5,9,13)`, `(2,6,10,14)`, and `(3,7,11,15)`. This predicts a joint relationship between two plaintext bytes and their two corresponding key bytes. Cache warmth and access order determine its strength. ([source, lines 870–873](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c); [CPU cache notes](https://people.rit.edu/bbbics/622-MaG6x3Wa/cpu.md))

## Other encryption lookups

**H3 — later-round `Te0..Te3` access:** Subsequent rounds use the same four tables, indexed by bytes of the previous round state. These indices depend on the key and plaintext, but after the first round they generally depend on several key bytes. Their cache behavior may contribute to whole-encryption timing and obscure or reinforce H1/H2. They are not direct single-original-key-byte indices. ([source, lines 875–939](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c))

**H4 — final-round `Te4` access:** The last round makes 16 `Te4` lookups. For output byte `j`, its lookup index is `S⁻¹(ct[j] XOR last_round_key[j])`, since `Te4` applies the AES S-box and the output is then XORed with that final round-key byte. This offers a *single last-round-key-byte* hypothesis from ciphertext and timing. It concerns expanded-key bytes; translating a recovered last-round key to the original AES key requires reversing the key schedule. Shared `Te4` line reuse across 16 accesses may also affect timing. ([source, final round near lines 1000–1035](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c))

## Outside the measured operation

**H5 — key expansion (excluded):** `rijndaelKeySetupEnc` indexes `Te4` with individual bytes of key-schedule words. For AES-128, the first expansion step uses the original key's final four bytes (`rk[3]`). The FAQ confirms that the round keys are prepared before the timer starts, so this cannot directly contribute to `t`. ([source, lines 728–751](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c))

**H6 — decryption path (excluded):** `rijndaelDecrypt` uses `Td0..Td3`, but the FAQ confirms that only `rijndaelEncrypt` is timed. These decryption tables cannot directly contribute to `t`. ([source, decryption beginning near line 1040](https://people.rit.edu/bbbics/622-MaG6x3Wa/rijndael-alg-fst.c))

The CPU notes report a 32 KiB, four-way L1 data cache with 256 sets and 32-byte lines, plus a 256 KiB L2 cache with 32-byte lines. A lookup has a variable cost only when cache state, contention, or another memory effect makes the chosen address matter; the source alone does not prove a measurable timing difference. ([CPU notes](https://people.rit.edu/bbbics/622-MaG6x3Wa/cpu.md))
