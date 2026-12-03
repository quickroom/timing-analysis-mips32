# Trace data guide

The supplied datasets are already present as `t00.tar.gz`, `t01.tar.gz`, and `t11_blind.tar.gz`. Each archive contains one same-named JSON file. The loader reads the archives directly, so extraction is optional.

| Dataset | Role | Traces | `t` range | Key fields |
| --- | --- | ---: | ---: | --- |
| `t00` | Training | 1,048,576 | 6,242–114,356 | Populated |
| `t01` | Training | 1,048,576 | 6,322–125,476 | Populated |
| `t11_blind` | Blind | 1,048,576 | 6,273–146,323 | All zero placeholders |

## Format and fields

Each JSON document has top-level fields `k`, `k0` through `k10`, `traces`, and `debug`. The `k` and `k0` values are identical in each file. Each key field is a 32-character hexadecimal string (16 bytes). The training files contain populated key values; every key field in the blind file is `00000000000000000000000000000000`. Treat those blind values as hidden-label placeholders, not as the actual key. `debug` is an integer; its meaning is not described in the files.

`traces` is an array of objects, each with exactly these fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `pt` | 32-character hex string | Plaintext input, 16 bytes |
| `ct` | 32-character hex string | Ciphertext output, 16 bytes |
| `t` | integer | Encryption latency in CPU cycles |

For example, `{"pt":"95bb3000e9363c36e5b30725b44e9894","ct":"0686682025f2878c5ef556830627da09","t":17128}` is the first `t00` trace. The JSON itself does not name the unit, but the [project FAQ](https://people.rit.edu/bbbics/622-MaG6x3Wa/) states that `t` is the CPU cycle difference around one call to `rijndaelEncrypt` with the round keys already prepared. Thus key expansion and decryption are outside the measurement.

## Load the data

Run `python3 load_data.py` for a summary of all three archives. In Python:

```python
from load_data import load_dataset

data = load_dataset("t00.tar.gz")
trace = data["traces"][0]
plaintext = bytes.fromhex(trace["pt"])
ciphertext = bytes.fromhex(trace["ct"])
timing = trace["t"]
```

`load_dataset` also accepts an extracted `.json` file and uses only Python's standard library. It loads one complete JSON document into memory, so process the three datasets sequentially if memory is limited.
