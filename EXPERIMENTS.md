# Experimental record

## Design and sequence

The initial protocol is preserved in [PROTOCOL.md](PROTOCOL.md). Its path prefix refers to the working copy of this repository. The team recorded the design locally before the first held-out grid. There was no external preregistration. Source fingerprints are in [results](results/).

Development used seeds below 1,000. A pilot tested command multipliers 0.72, 0.78, 0.80, 0.82, 0.84, 0.86, 0.88, 0.90, 0.92, 0.94, 0.96 and 0.98 under 3.5× parameter variation on 100 development seeds. A multiplier of 0.90 avoided both premature trips and missing probe responses in that pilot. The retuned baseline uses this amplitude in both shift suites. The nominal fixed controller uses 1.00. The guard clips the nominal target at the measured proximal angle on first contact plus an allowance, before applying the same per-finger gain perturbation.

The model XML has SHA-256 `51306a1d8e8b27ab2e5d6e0dca3cc2f709acfd9cbe23104a84667de44720d4a7`. Meshes are separate dependencies. The 31 body joint count in the model name excludes the hand joints. The evaluated Omni apparatus retains 14 arm joints, 22 hand joints, 10 coupling constraints and 26 position actuators. The fingers and key caps interact in MuJoCo, and software routes thresholded key travel to the lamps. No camera, hidden permutation or key state is passed to the probe policy. The local guard receives per-finger contact flags and proximal angles. The scoring code reads physical travel.

| Suite | First seed | Worlds | Policies | Difference from nominal |
|---|---:|---:|---:|---|
| main | 10000 | 2400 | 15 | Five probes, plus a direct oracle |
| mild | 20000 | 900 | 5 | 0.22 erasure, 0.02 flip |
| clean | 30000 | 300 | 4 | No readout noise |
| budget | 40000 | 900 | 9 | Three to seven probes |
| burst | 50000 | 900 | 5 | Cyclic block of two or three missing lamps per round |
| shift | 60000 | 1200 | 7 | 3.5× variation, controller ablations |
| severe | 70000 | 900 | 6 | 4× variation, controller ablations |
| open | 80000 | 900 | 7 | Portable two-bank fixture |
| followup | 100000 | 2400 | 7 | Schedule selected after the live sessions |
| control | 110000 | 2400 | 5 | Probe sequence and goal controls |

The first eight suites have 74,400 policy-world rows. The two new splits have 16,800 and 12,000. The [live sessions](live/README.md) use seeds 90000 through 90023. They are outside all ten suites. The electronic wiring is a random permutation, so different worlds can share a permutation. New seeds do not imply all wirings are unique.

[The follow-up](FOLLOWUP.md) used a schedule sweep on ideal execution with development seeds only. Run `python sweep.py` to reproduce [the pilot](results/sweep.txt). Each row gives two starting masks, three subsequent probe sizes, a scoring rule (g for goal pairs or e for entropy), and rates for goal choice and whole wiring recovery. Spread uses masks 7 and 25, followed by adaptive probes of sizes 3, 3 and 2. The unassisted agent program in [choose.py](live/raw/choose.py) has its own variable schedule. It was held fixed for the follow-up. The separate timing test replays the first 300 histories for each method in one process in shuffled method order, rechecking actions. It excludes physics and model inference.

For the replay diagnostic, seed 110000 + i receives the probe sequence from seed 100000 + ((i + 1) mod 2400) in the spread follow-up, matching target cardinality. The first pairing by equal row index changed target cardinality because 10,000 is not divisible by three. This pairing is retained as `other`. Both controls decode their own observations. The `decoy` control rotates the requested lamps by one during probe scoring and restores the actual target for decoding. This can retain some of the original targets. The diagnostic is exploratory.

## Reading the logs

Use gzip in text mode and preserve leading zeros in `truth` and `readings`. Key zero is the left index finger, followed by middle, ring and little. Keys four through seven are the corresponding right fingers. Bit zero is lamp A or key zero.

| Field | Meaning |
|---|---|
| suite, seed, method | Unique trial identifier. A colon suffix sets the round budget. |
| goal, truth | Lamp mask and eight lamp-to-key digits in A to H order. Evaluation only. |
| probes, readings | Dot-separated masks and ternary observations. A question mark denotes a missing reading. |
| guess, correct, final | Chosen key mask, required key mask and measured lamp mask using the final 50 ms mean. |
| decision, mapping | Exact chord choice and exact wiring estimate. Wiring ties use lexicographic order. |
| success, early, held | Strict physical success, premature activation and full commit test. |
| missed, peak_mm | Number of mismatched shallow chords and maximum key travel during any probe. |
| confidence, rounds, touches | Chord mass, shallow rounds and commanded single-finger presses. Independent decoding retains collision mass outside the legal chords. |
| cpu_ms, total_ms | Process CPU for policy calls and full episode, including simulation for the latter. |

A shallow response uses the mean of the last 20 hold samples at a 3 mm threshold. Any shallow sample at or above 12 mm means the task failed. Execution continues only for diagnostics. Success also requires the correct lamp set at all 20 final samples and no wrong key reaching 12 mm during the entire commit. The summary `final` mask alone cannot establish success.

[summary.csv](results/summary.csv) reports Wilson 95% intervals for success. [paired.csv](results/paired.csv) reports ordered differences a minus b, with paired wins and losses and percentile intervals from 20,000 bootstrap resamples within each goal size. Intervals are descriptive, without multiplicity correction. [size.csv](results/size.csv) separates goal sizes. All rates use fractions. Failed trajectories remain in the denominators. The included hashes identify the evaluated source snapshots, not an independent timestamp.

## Scope

For reproducibility, the runner passes an offset seed to policies. A random baseline uses it for sampling. The replay control uses it to select donor trials. No supplied policy computes wiring or noise from seeds. Do not expose simulator seeds to untrusted policies. The current harness assumes trusted code.

The task was built to make sensing and inference measurable. It uses a known one-to-one prior and a calibrated workcell. The controller has privileged knowledge of the key geometry and a contact indicator. The inference model assumes intended presses succeed and the prior and nominal channel match the test generator. The apparatus omits self-collision, free-base motion, vision and communication latency. Results do not establish performance on real panels, unseen mechanisms or standard visual benchmarks.
