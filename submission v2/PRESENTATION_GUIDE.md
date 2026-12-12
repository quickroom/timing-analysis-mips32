# Presentation guide: Timing Analysis on MIPS32

This is an aid for `Timing_Analysis_on_MIPS32_Presentation.pptx`. Each slide also has speaker notes in the deck that can be read aloud. This guide explains the background of each slide, how to read its figure, the numbers to remember, and the questions the audience may ask.

## Overall plan

- **Length:** 15 minutes, 11 slides. The notes add up to about 14 minutes, which leaves time for changing speakers.
- **Audience:** the class knows the problem statement and the Bonneau and Mironov paper. The talk focuses on what was particular to our board, our data and our results.
- **Story:**
  1. Our board has 8 table entries per cache line, so we attacked the last round.
  2. 42% of our traces carry no signal, so the filter decided whether the attack worked.
  3. Three attacks give the same blind key.
  4. The expanded attack needs 8 times fewer traces than the simple attack.
  5. Several other methods did not recover the full key.

| # | Slide | Time | Section |
|---|---|---|---|
| 1 | Title | 0:30 | Introduction |
| 2 | Our target and data | 1:00 | Introduction |
| 3 | The timing leakage we exploit | 1:30 | Leakage and data |
| 4 | The timing data and our filter | 1:30 | Leakage and data |
| 5 | Simple attack: one bucket collects the collisions | 1:30 | Attacks |
| 6 | Simple attack: from the fastest bucket to the key | 1:15 | Attacks |
| 7 | Expanded attack: collisions on the same cache line | 2:00 | Attacks |
| 8 | Key recovery results | 1:00 | Results |
| 9 | How many traces each attack needs | 1:30 | Results |
| 10 | From K10 to the master-key ranking | 1:00 | Results |
| 11 | Challenges and limitations | 1:30 | Challenges |

A possible split for four speakers, still to be decided by the group:
- Speaker 1: slides 1 to 3
- Speaker 2: slides 4 to 6
- Speaker 3: slides 7 to 9
- Speaker 4: slides 10 and 11

## Notation used on the slides

| Symbol | Meaning |
|---|---|
| K0 | master key, the key asked for in the task |
| K10 | last round key, the key our attacks recover first |
| k_i | byte i of K10 |
| c_i | byte i of the ciphertext |
| S, S⁻¹ | AES S-box and its inverse |
| Te4 | the lookup table used in the last round |
| ⊕ | XOR |
| line(x) | cache line of table index x, equal to x >> 3 (x divided by 8) |
| g_i | a guess for k_i |
| Δ_j | k_0 ⊕ k_j |

---

## Slide 1. Title

**Goal:** introduce the topic and the team.

**Talk about:**
- We attacked AES-128 on a MIPS32 board with a cache-collision timing attack.
- Our assigned dataset is t11_blind.
- The talk focuses on what was particular to our case.

---

## Slide 2. Our target and data

**Goal:** give the facts the rest of the talk depends on.

**Talk about, one row at a time:**
- **Hardware.** MediaTek MT7621 with a MIPS 1004Kc core. The AES code is the table-based reference code with full loop unrolling.
- **Cache.** The L1 line is 32 bytes and a table entry is 4 bytes. One line holds 8 entries, and a table of 256 entries covers 32 lines. Stress the number 8: it explains why the first-round attack fails (slide 3) and why the expanded attack is 8 times better (slide 9).
- **Traces.** 2^20 = 1,048,576 traces per recording. Each trace gives the plaintext, the ciphertext and one total time t in CPU cycles. There are no per-round times.
- **Keys.** t00 and t01 come with the key and all round keys, and we used them to test every attack and choose the filter. t11_blind has no key information.

**Possible questions:**
- *Does the time include the key expansion?* No. The round keys are prepared before the timed call.

---

## Slide 3. The timing leakage we exploit

**Goal:** explain why some encryptions are faster, and why we attack the last round.

**How to read the diagram:**
- The top row is Te4 in memory, cut into its 32 cache lines. One line is orange.
- The dashed lines zoom into that line, which holds 8 table entries.
- Two lookups of the same encryption fall into this line (the two orange entries).
  - The first lookup misses, so the line is loaded from memory.
  - The second lookup finds the line already in the cache, so it hits.
- One miss is saved, so this encryption is a little faster.

**Talk about:**
- **Last round.** It has no MixColumns, so each ciphertext byte is one key byte XOR one S-box output: c_i = k_i ⊕ S[x].
- **All 16 last-round lookups use Te4.** Any pair of bytes can collide.
- **Many traces.** A saved miss is a few tens of cycles. One trace varies by hundreds of cycles, so the effect appears only in averages over many traces.
- **Why not the first round?** A first-round attack sees which cache line was used. The line number is the upper 5 bits of the 8-bit index, so 3 bits of every key byte stay hidden. With 8 entries per line this is a large loss, so we moved to the last round.

**Possible questions:**
- *Why does the last round help with the 3 hidden bits?* In the last round the ciphertext is known, so we can compute the exact index for each key guess. We do not need to observe the index through the cache.

---

## Slide 4. The timing data and our filter

**Goal:** show the raw times and explain the filter.

**How to read the figure** (the same figure as in the report):
- **Rows:** t00, t01, t11_blind.
- **Left column:** all times, log count. Most traces are below 20,000 cycles. A few far outliers reach up to about 146,000 cycles.
- **Middle column:** zoom to the 99.5th percentile, log count.
  - A narrow main peak near 7,400 cycles.
  - A valley between about 8,500 and 10,500 cycles.
  - A slow group of several peaks up to 18,000 cycles.
  - The dashed line is 2·min(t).
- **Right column:** the 50th, 90th and 99th percentile of blocks of 4,096 consecutive traces, plotted against the trace index. Flat lines mean the timing is stable over the recording. In the blind row the lines move a little at about trace 610,000.

**Talk about:**
- **Main peak:** 57% of traces. **Slow group:** 42%, cause unknown.
- **Our filter:** we keep t < 10,000. This cutoff lies in the empty valley, so its exact value hardly matters.
- **The 120-pair attack** used the rule of the paper, t ≤ 2·min(t). On the blind set this is 12,546 cycles and keeps 67.5% of the traces.
- **The blind shift** at trace 610,000 did not need a correction. The same cutoff works on the full blind set.
- Slide 6 shows why the slow group has to go.

**Possible questions:**
- *What is the slow group?* We do not know. Possible causes are other activity on the board or a different cache state, but we did not test this.
- *Why not use the 2·min(t) rule for all attacks?* With the simple attack, the first filter that kept the slow group (18,000 cycles) failed on the training keys. The 10,000 cutoff removes the slow group completely and worked on both training sets.

---

## Slide 5. Simple attack: one bucket collects the collisions

**Goal:** explain the idea of the simple attack with no data yet.

**Talk about:**
- Take one pair of ciphertext bytes, c_i and c_j.
- For each trace compute d = c_i ⊕ c_j. This is a number from 0 to 255, so it sorts the trace into one of 256 buckets.
- Average the encryption time in each bucket.
- **Left box, same table index.** Both lookups return the same S-box value α. Then c_i = k_i ⊕ α and c_j = k_j ⊕ α, so α cancels in c_i ⊕ c_j. Every trace with this collision lands in the bucket d = k_i ⊕ k_j. These traces saved a miss, so this bucket has the lowest average time.
- **Right box, different table index.** The S-box outputs differ, so d is some other value. These traces spread over the other 255 buckets.
- Everything else that changes the time, such as the other lookups or interrupts, is spread evenly over all buckets. It only adds noise.

**Simple example to use if needed:** suppose k_0 ⊕ k_1 = 0xcb. Every trace where bytes 0 and 1 use the same table index has c_0 ⊕ c_1 = 0xcb. So bucket 0xcb holds only traces with that collision, and it is a little faster than the other 255 buckets.

**Possible questions:**
- *How many traces are in one bucket?* About 600,000 kept traces divided by 256 buckets, so about 2,300.
- *Do traces with a collision also land in other buckets?* No. A same-index collision always gives d = k_i ⊕ k_j. Traces in that bucket all have this collision.

---

## Slide 6. Simple attack: from the fastest bucket to the key

**Goal:** show the attack on real data and finish the key recovery. This figure also proves the slow group has no signal.

**How to read the figure:**
- Data: training set t00, so the key is known. Byte pair 0 and 1.
- **x-axis:** the bucket d = c_0 ⊕ c_1, from 0 to 255.
- **Bars:** one bar per bucket. The height is the bucket's average time minus the average over all 256 buckets, in cycles. A bar below zero means traces in that bucket are faster than average.
- **Orange bar:** the bucket the true key predicts, d = k_0 ⊕ k_1 (0xcb for t00).
- **Left panel, only traces below 10,000 cycles (main peak).** The orange bar is about 40 cycles below the mean. It is the lowest of all 256 bars (rank 1), and every other bar stays within about ±13 cycles. The attack picks the lowest bar.
- **Right panel, only traces between 10,000 and 18,000 cycles (slow group).** The bars vary by up to ±100 cycles. The orange bar is only rank 94 of 256, so it cannot be found. These traces carry no usable signal.
- **Conclusion for the filter:** mixing the slow group into the averages hides the dip. This is why our first cutoff at 18,000 failed and why we keep only t < 10,000.

**Talk about the two steps:**
1. Repeat for the 15 pairs (0, j), j = 1 to 15. The lowest bucket of each pair gives Δ_j = k_0 ⊕ k_j.
2. Only k_0 is unknown. Try its 256 values, which fixes every k_j = k_0 ⊕ Δ_j. Reverse the key schedule and test each key on one known plaintext and ciphertext. Exactly one passes.

**Possible questions:**
- *Why only pairs with byte 0?* 15 values of Δ_j are enough to fix all bytes once k_0 is known. The other pairs give no new unknowns.
- *Is the 40-cycle dip one cache miss?* It is the average gain of the traces in that bucket. We did not measure the cost of a single miss on this board.

---

## Slide 7. Expanded attack: collisions on the same cache line

**Goal:** explain the stronger attack and the two ways the group combined it.

**Talk about, left side:**
- On this board, two different entries of one line also give a hit. The simple attack ignores these.
- **The condition.** Guess both key bytes g_i and g_j. From the ciphertext, compute the table index of each lookup as S⁻¹[c ⊕ g], then its line as index >> 3. If both lines are equal, predict a collision.
- **The table.** For each of the 256 × 256 guesses, average the time of the traces with a predicted collision. The correct guess has the lowest average.
- **The gain.** A line holds 8 entries, so each pair sees 8 times more collisions than with same-index collisions only.

**Talk about, right side, two ways to combine the pair tables:**
1. **15 pairs.**
   - Uses only the pairs (0, j).
   - For each guess g_0 of k_0, add up the best value in each of the 15 tables.
   - Test full keys from the best g_0 down, with each other byte set to its best partner.
2. **120 pairs.**
   - Uses all byte pairs.
   - In each table the 16 lowest entries get weights 16 down to 1.
   - Min-sum belief propagation finds the 16-byte key that agrees best with all 120 tables.

Both versions use the same leakage model. They differ in how many tables they use and how they combine them.

**Possible questions:**
- *Why does the expanded attack recover all 8 bits of a key byte?* The ciphertext is known, so each guess gives an exact index, and only the correct guess makes the predicted collisions agree with the times. The 3 low bits matter because a wrong guess moves lookups to other lines.
- *How expensive is it?* Each table is built from a 256 × 256 histogram of (c_i, c_j) with a few matrix products. The 15-pair attack runs in about one second per dataset.

---

## Slide 8. Key recovery results

**Goal:** state the result clearly.

**Talk about:**
- All three attacks give the same keys for t11_blind:
  - K10 = 30bfd5db843251e52c3d452e7522a7c2
  - K0 = ff418fff04b26dda29b32b5849a6f1b9
- All three also recover the known keys of t00 and t01. The training keys are:
  - t00: K0 = 8d934ff407d6651972ff6bb3ad781a32
  - t01: K0 = 2058e696f89b29a05e08e3cf7880bbee
- Encrypting every blind plaintext with K0 reproduces all 1,048,576 recorded ciphertexts, so the key is correct.

**Possible questions:**
- *Could the three attacks agree on a wrong key?* No. The key reproduces every recorded ciphertext, which a wrong key cannot do.

---

## Slide 9. How many traces each attack needs

**Goal:** compare the simple and the expanded attack.

**How to read the chart:**
- **x-axis:** number of raw traces drawn at random from t11_blind, from 8k (2^13) to 1M (2^20). Five random subsets per size, with the same filter applied.
- **y-axis:** mean rank of the correct K0 byte over the 16 bytes and five subsets. 1 is best. About 128 means the attack is guessing.
- **Orange:** simple attack. **Teal:** 15-pair expanded attack. Both ran on the same subsets.

**Talk about:**
- **Expanded attack:** rank 1 from 2^15 = 32,768 raw traces. About 18,700 traces remain after the filter.
- **Simple attack:** rank 1 from 2^19 = 524,288 raw traces. At 2^18 the mean rank is 53, because some subsets succeed and others fail.
- **The factor of 8** equals the 8 entries per cache line.
- **The paper** reports a similar gain on a Pentium III.
- **The 120-pair attack** was run only on the full dataset, so its minimum number of traces is unknown.
- **The jump.** The curves jump from about 120 straight to 1, which slide 10 explains.

**Possible questions:**
- *Why no error bars?* Each point is a mean over five subsets. The jump makes the result clear: below the threshold the key is not found, above it the key is found in every subset.

---

## Slide 10. From K10 to the master-key ranking

**Goal:** explain how the required K0 rankings are produced and why they look all-or-nothing.

**Talk about:**
- **Reversing the key schedule.** The AES-128 key schedule can be run backwards, so K10 gives K10, K9, ..., K0 (the boxes). Each word follows w_(i−4) = w_i ⊕ f(w_(i−1)).
- **Each byte of K0 depends on all 16 bytes of K10**, so a K0 byte cannot be ranked on its own.
- **Ranking steps:**
  1. List the 8,192 best K10 candidates from the attack scores, best first.
  2. Reverse each to K0 and test it on one known plaintext and ciphertext. A key that passes moves to the front.
  3. For each K0 byte, rank the 256 values in the order they first appear in the list.
- **Result:** for t11_blind all 16 K0 bytes have rank 1. The complete 16 × 256 tables are in the report appendix.
- **All-or-nothing:** one wrong byte in K10 changes every byte of K0.
  - If the list contains the exact K10, all bytes have rank 1.
  - If not, the ranks look random.
  - Ranks 2 to 256 come from wrong candidates and carry no information.

**Possible questions:**
- *Why 8,192 candidates?* It is enough that every one of the 256 values appears for each byte, which completes the ranking.

---

## Slide 11. Challenges and limitations

**Goal:** be honest about what failed and what the result depends on.

**Talk about, left column (methods that did not recover the full key):**
- **First-round attack:** sees only 5 of 8 index bits.
- **Filter at 18,000 cycles:** keeps the slow group, which hides the dip (slide 6).
- **Other methods from the group:**
  - scoring each K10 byte on its own
  - correlation with Hamming-weight models
  - templates profiled on the other training key
  - a small neural network

  Some of these improved the rank of a few bytes, but none recovered a full key.
- **Two weaker expanded variants:** 16 adjacent pairs, and coordinate descent over the 120 pairs. Both failed on the training keys. With the 2·min(t) filter, only the full 120-pair belief propagation worked.

**Talk about, right column (limitations):**
- The filter drops 42% of the traces, and we do not know the cause of the slow group.
- The cutoff was chosen on the training sets. It assumes the blind recording behaves the same way.
- The simple attack has a small margin. Below about 2^19 traces it may fail.
- All attacks assume Te4 is not in the cache at the start of each encryption and starts on a cache-line boundary. On another build or with a warm cache they may fail.

End with "Thank you, we are happy to take questions."

**Possible questions:**
- *How would you protect this implementation?* Use a constant-time AES, such as a bitsliced implementation or hardware AES instructions, so that no table lookup depends on the key.
- *Would the attack work on another board?* Only if the cache behaviour is similar. The line size sets the gain of the expanded attack, and the filter has to be chosen again for the new timing distribution.

---

## Numbers to remember

| Fact | Value |
|---|---|
| Traces per dataset | 1,048,576 (2^20) |
| Entries per cache line | 8 |
| Main peak / slow group | 57% / 42% |
| Our cutoff | t < 10,000 cycles |
| 2·min(t) on t11_blind | 12,546 cycles, keeps 67.5% |
| Dip in t00 pair (0,1), main peak | about 40 cycles, rank 1 of 256 |
| Same bucket, slow group | rank 94 of 256 |
| Expanded attack, rank 1 from | 2^15 = 32,768 raw traces |
| Simple attack, rank 1 from | 2^19 = 524,288 raw traces |
| Blind K10 | 30bfd5db843251e52c3d452e7522a7c2 |
| Blind K0 | ff418fff04b26dda29b32b5849a6f1b9 |
