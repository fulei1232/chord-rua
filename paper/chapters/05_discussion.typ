= Discussion

Wiring recovery and task success can rank the same policies in opposite order. With two singleton probes left, focus succeeded more often than fullsingle despite recovering fewer wirings. If two wirings differ only by a swap between target lamps, distinguishing them cannot change the goal chord. A second goal that includes just one of those lamps would make the distinction useful. Reusing the panel across goals could therefore change which policy to prefer.

The singleton and rotated-goal comparisons show when the target matters for probe choice. At the same budget of 14 touches, focus had no clear advantage over the fixed sparse code. On fresh trials, spread reserved eight touches for adaptive probes and outperformed both. Its success rate was close to those of the other policies using the same schedule. At 20 touches, active improved on ECC but performed much like agnostic and entropy. These comparisons give stronger support to adapting the probes than to any one scoring rule.

At four times nominal mechanical variation, active chose and held the correct chord in 784 trials. In 26 of these, a probe had already triggered a key despite the contact guard. Without the guard, lowering the fixed amplitude reduced premature activation but increased mismatches between commanded and registered keys. The decoder assumes exact execution, so it can mistake a missed press for evidence against the true wiring.

Nair et al. inferred switch relations from images @lights. ChordRUA supplies discrete lamp readings, isolating probe choice from visual recognition. As in FlashRUA @flashrua, a local controller reacts to contact between planning decisions. The simulations leave open how reliably an agent could locate and operate a physical panel from images.

The decoder's uniform prior matches the simulated distribution of wirings. If nearby keys and lamps were more likely to connect, the decoder would ignore that information. A single key driving two lamps would fall outside the model. Even for one-to-one wiring, limiting probe scoring to 64 candidates leaves the factorial cost of enumerating wirings for decoding.
