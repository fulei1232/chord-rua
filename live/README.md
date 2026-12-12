# Two live coding sessions

Each fresh GPT-6.3 Astra session received one batch of 24 English requests. We issued the same task constraints and six rounds of interaction. Both sessions had Python and numerical libraries. The raw session wrote its own solver, while the aided session received a specified focus policy. The sessions used separate logs. Access restrictions were instructions, not a sandbox. No score was returned before the last action. A launcher argument error in the raw session was corrected before the first accepted action.

The files under raw and aided preserve the scripts used by each session. Their original launchers expected working directories with a turn command and temporary text files. Use the top-level replay_live.py to recompute the actions directly from the logs. The hardware-independent check replays decisions only. Use arena.py for physical replay. Each log contains five arrays of observations and a final record of outcomes. Each action is a decimal bit mask. Both sessions parsed all 24 requests into the intended sets. The requests and the expected sets are in arena.py.

## Shared task brief

Each world has eight keys and eight lamps. Lamp A is the leftmost. An unknown uniform permutation remains fixed within a world. A shallow press of up to four keys returns eight ordered lamp readings. Each reading is missing with probability 0.35, and a visible reading flips with probability 0.03. Use five shallow rounds with a total of at most 14 finger presses. Commit once with one to four keys to light exactly the requested lamps. No retries. Use only the turn interface, self-written scripts and the permitted libraries. Do not inspect the hidden state or scores.

For the aided session, the agent also received the focus constructor, the three policy calls, and the instruction to use this policy on all worlds. No generated reasoning traces are included. Each batch was a single coding session. The 24 requests do not represent independent samples of language model behavior.
