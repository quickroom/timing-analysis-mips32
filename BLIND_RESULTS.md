# Blind dataset results

The chosen first-round method was run on `t11_blind.tar.gz` using templates learned from both labeled datasets. The complete 16 × 256 score table is `improved_scores.csv`; `blind_ranked_guesses.csv` sorts all 256 guesses for each byte by descending score. Ranks use competition ranking, so tied guesses share a rank.

**Top full-key candidate (deterministic tie break):** `08287028b89868f86088c070b8402830`

| Byte | Equally top-ranked guesses | Selected byte |
| ---: | --- | --- |
| 0 | `08`, `09`, `0a`, `0b`, `0c`, `0d`, `0e`, `0f` | `08` |
| 1 | `28`, `29`, `2a`, `2b`, `2c`, `2d`, `2e`, `2f` | `28` |
| 2 | `70`, `71`, `72`, `73`, `74`, `75`, `76`, `77` | `70` |
| 3 | `28`, `29`, `2a`, `2b`, `2c`, `2d`, `2e`, `2f` | `28` |
| 4 | `b8`, `b9`, `ba`, `bb`, `bc`, `bd`, `be`, `bf` | `b8` |
| 5 | `98`, `99`, `9a`, `9b`, `9c`, `9d`, `9e`, `9f` | `98` |
| 6 | `68`, `69`, `6a`, `6b`, `6c`, `6d`, `6e`, `6f` | `68` |
| 7 | `f8`, `f9`, `fa`, `fb`, `fc`, `fd`, `fe`, `ff` | `f8` |
| 8 | `60`, `61`, `62`, `63`, `64`, `65`, `66`, `67` | `60` |
| 9 | `88`, `89`, `8a`, `8b`, `8c`, `8d`, `8e`, `8f` | `88` |
| 10 | `c0`, `c1`, `c2`, `c3`, `c4`, `c5`, `c6`, `c7` | `c0` |
| 11 | `70`, `71`, `72`, `73`, `74`, `75`, `76`, `77` | `70` |
| 12 | `b8`, `b9`, `ba`, `bb`, `bc`, `bd`, `be`, `bf` | `b8` |
| 13 | `40`, `41`, `42`, `43`, `44`, `45`, `46`, `47` | `40` |
| 14 | `28`, `29`, `2a`, `2b`, `2c`, `2d`, `2e`, `2f` | `28` |
| 15 | `30`, `31`, `32`, `33`, `34`, `35`, `36`, `37` | `30` |

Each top group has 8 guesses; their combinations yield **281,474,976,710,656 equally top-scoring full keys** under this separable score. The selected candidate takes the smallest byte in each tied group. The low three bits of every byte remain unresolved by this cache-line model, and the training validation was weak, so this candidate is a ranking output rather than a verified key.

Reproduce all files with `python3 rank_blind.py`. To regenerate rankings from the existing score table, use `python3 rank_blind.py --reuse-scores`.
