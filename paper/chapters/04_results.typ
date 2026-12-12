= Results

== Chord success and wiring recovery

Outside the two mechanical shift suites, chord choice and physical success agreed in all 89,400 runs, including 2,400 direct oracle commits. No probe activated a key prematurely or registered a different chord. In these conditions, differences in success reflect key selection.

With five probes and 20 touches, active succeeded in 2,153 of 2,400 main trials (89.7%) and ECC in 2,040 (85.0%). Of the trials on which their outcomes differed, 180 favored active and 67 favored ECC. The paired gain was 4.71 percentage points (95% interval 3.46 to 5.96). Both agnostic and entropy achieved 89.5%. The intervals for active's 0.21-point lead over each spanned zero (−0.42 to 0.83 against agnostic and −0.63 to 1.04 against entropy). Mean policy CPU time per episode was 1.65~ms for active, 0.75~ms for ECC and 3.21~ms for entropy.

At 14 touches, focus succeeded more often than the other adaptive singleton policies despite recovering fewer complete wirings. With 79.6% success, focus led fullsingle by 2.21 points (1.17 to 3.25) and entsingle by 1.92 points (0.79 to 3.04). Full wiring recovery reached 58.2% for focus, 63.7% for fullsingle and 64.6% for entsingle. In 584 of its 1,911 successes, focus estimated the wiring incorrectly. The fixed sparse code achieved 78.9% success, leaving a difference of 0.75 points for focus (−1.21 to 2.79).

Holding the probes fixed separated the effect of decoding from probe selection. With ECC probes, joint decoding raised success from 55.1% with independent lamp estimates to 85.0%. With active probes, 80 trials succeeded only when the decoder summed posterior mass by chord. Another 51 succeeded only when it chose the chord of the most probable wiring. Summing by chord thus gained 1.21 points (0.29 to 2.17).

== Probe budget and readout noise

With noiseless readings, three address probes and seven serial probes each recovered the wiring and succeeded in all 300 trials. The shorter sequence required 12 touches versus seven for serial. With the main erasure and flip rates, the same three address probes yielded 51.8% success in 900 trials. Active led ECC by 1.78 points at four probes and 2.00 points at six. By seven probes, active reached 98.3% and ECC 97.7%, a difference of 0.67 points (−0.11 to 1.56).

At five probes, active exceeded ECC by 1.56 points under milder noise (0.56 to 2.67) and 4.67 points during adjacent lamp outages (2.56 to 6.78). In each suite entropy recorded two more successes than active in 900 trials. On the separate two-link fixture, active achieved 88.1% success against 86.2% for entropy and 83.4% for ECC.

== Premature activation

At 3.5 times nominal mechanical variation, active chose the correct chord in 90.8% of trials both with the contact guard and at fixed nominal amplitude. Premature activation fell from 27.8% at fixed amplitude to 0.7% with the guard, and success rose from 66.1% to 90.3%. Retuning the fixed amplitude narrowed the guard's advantage to 2.33 points (1.33 to 3.33). At four times nominal variation the gap reached 7.89 points (5.67 to 10.22). Direct oracle commits succeeded in all 2,100 trials across both shifts.
