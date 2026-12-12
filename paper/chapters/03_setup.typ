= Experimental setup

== From finger motion to lamp readings

We simulated contact in MuJoCo 3.17.0 @mujoco at 2.5~ms intervals. The Omni model retained both seven-joint arms and the coupled Revo2 hands, with the torso fixed and gravity compensated. Arm servos held the palms over two banks of four spring-loaded keys. Only the four non-thumb fingers per hand could collide with the keys. A separate fixture replaced the arms and hands with eight mounted two-link fingers.

Each probe ramped the selected proximal joint targets over 100~ms, held them for 100~ms and released them over 150~ms without resetting the simulation. At first contact during the ramp, a local guard capped each finger's nominal target at its measured angle plus a finger-specific allowance (0.074 to 0.095~rad on Omni). The panel classified a key as pressed if its mean travel during the last 50~ms of the hold reached 3~mm. The hidden wiring routed these bits to lamps. The policy received only the noisy lamp readings after each probe.

The primary outcome was successful execution. Any key reaching 12~mm during a probe, including release, counted as a failure even though the episode continued. During the 200~ms commit, no key outside the goal chord could reach 12~mm at any step. Every required key had to reach or exceed that depth at all 20 samples of the final 50~ms. We scored chord choice and full wiring recovery separately to distinguish inference errors from execution failures.

== Paired comparisons

We froze the policies after development on seeds below 1,000. Test suites used disjoint seeds starting at 10,000. Methods shared the same wiring, goal, mechanics and noise masks for each seed. We sampled wirings uniformly and balanced goals across sizes of two, three and four lamps, drawing uniformly within each size. In 2,400 main trials per method, each reading was independently erased with probability 0.35 or, if visible, flipped with probability 0.03. We also tested milder noise (0.22 and 0.02), noiseless readings and outages of two or three adjacent lamps in cyclic order (mean 2.8).

At five rounds, active and ECC each used 20 touches, counting one per commanded finger per probe. We compared focus with sparse and fixed or adaptive singleton continuations at 14 touches. Other controls varied the decoder and probe budget or supplied the correct chord without probing.

We independently sampled uniform offsets of up to (1, 0.7, 0.85)~mm along the three key position axes. Stiffness (42 ± 10~N/m), damping (1.4 ± 0.22~N~s/m) and finger amplitude (±4.5%) also varied independently and uniformly. We scaled these ranges by 3.5 and 4 to test the guard against fixed amplitudes. We selected 90% of nominal probe amplitude for the retuned control from a sweep of 12 settings on seeds 0 to 99 at 3.5 times nominal variation.

We used 95% Wilson intervals for success rates and 95% percentile intervals for paired differences from 20,000 bootstrap resamples of seeds within goal size, without multiplicity adjustment. We timed policy calls and the full episode separately in process CPU time on an Intel Core i9-14900K with 19 workers, single-threaded BLAS, Python 3.11 and NumPy 2.4.6.
