= From lamp readings to a goal chord

== Joint decoding

A hidden permutation $h$ connects lamp $j$ to key $h(j)$. For a target set $G$ of $k$ lamps, the goal chord is $C(h) = {h(j) bar.v j in G}$. Swapping two target lamps' keys changes the wiring but preserves the chord. We group wirings by their goal chord @ec2.

For a shallow probe $a$, the decoder assumes perfect execution and predicts $z_(h,j) (a) = 1[h(j) in a]$. Independently across lamps and probes, a reading is missing with probability $e$ and otherwise flips with probability $f$. With $u$ missing readings, $v$ visible readings and $m_h$ visible mismatches, the likelihood is $e^u (1-e)^v f^(m_h) (1-f)^(v-m_h)$. Canceling common factors with a uniform prior on $8! = 40 thin 320$ wirings gives
$ p_h = r^(m_h-m_min) / (sum_i r^(m_i-m_min)), quad
  r = f/(1-f), quad m_min = min_i m_i. $
For $f=0$ we use $0^0=1$. The decision
$ hat(C) = arg max_c sum_(h: C(h)=c) p_h $
minimizes chord error under this model. Confidence is the chosen chord's mass. Ties favor the smallest mask.

== Coding the probes

Mask bit $j$ selects key $j$. Each key's press history forms a codeword. Joint matching exploits the one-to-one wiring constraint @matching. Under ideal execution and readout, masks 170, 204 and 240 recover the full wiring by reading successive bits of each key's index, least significant first. Fewer probes yield at most four distinct histories. Swapping two indistinguishable keys preserves the entire transcript, even for adaptive probes.

The binary control cycles these masks. The error-correcting code (ECC) appends parity masks 150, 102, 90 and 60, giving minimum Hamming distance two after four probes and four after seven. The independent control uses ECC and sums products of separate lamp posteriors over assignments yielding each legal $k$-key chord, excluding collisions without renormalizing.

== Choosing a probe

After the three address probes, we bound the expected chord error $R(a)$ from probing $a$ once and decoding exactly. Retain the $K=64$ likeliest wirings in $T$, breaking ties lexicographically. For omitted mass $tau$, response likelihood $L_i (y)$ under probe $a$ and wiring $i$, and chord $C_i=C(i)$,
$ R(a) <= tau + sum_(i,j in T, i<j, C_i != C_j) sum_y min(p_i L_i (y), p_j L_j (y)). $
Each $y$ contributes total joint mass minus the largest chord mass to the error. Restricting to $T$ reduces total error by at most $tau$. For each $y$, pairing the largest remaining chord mass with each other mass and summing minima gives exactly the retained error. Including all pairs and splitting masses by wiring preserves the upper bound by subadditivity of the minimum in each argument.

Order each pair so $Delta = m_j - m_i >= 0$. Let $d$ count lamps with differing predictions. Under $j$, each such lamp contributes $+1, 0, -1$ with probabilities $(1-e)(1-f), e, (1-e)f$ for agreement, erasure and disagreement. Their sum $S$ gives $(p_i L_i)/(p_j L_j) = r^(S-Delta)$ for $0<f<1/2$, so
$ sum_y min(p_i L_i (y), p_j L_j (y)) = p_j bb(E)_j [r^(max(S-Delta, 0))]. $
We tabulate the expectation by convolution for $d <= 8$. It equals one for $Delta >= d$. We minimize the pair sum since $tau$ is constant across probes. This greedy bound can exceed one and gives no multiround optimality guarantee. With packed responses, scoring $A$ probes costs $O(A K^2)$ after selecting $T$. Updates and final decoding still scan all $8!$ wirings.

== Probe budgets and controls

The active policy scores the 35 four-key masks excluding key zero. Complements give equivalent evidence under symmetric noise and perfect execution. The focus policy scores all single keys, cutting five-probe cost from 20 to 14 commanded touches. Both allow repeats. The map control uses active probes and commits to the chord of the likeliest wiring. On the respective action sets, agnostic and fullsingle score all retained pairs, while entropy and entsingle maximize summed marginal lamp entropies after flips. The random control samples the 35 masks without replacement, while serial probes keys zero through six.

At 14 touches, fixedsingle follows the address probes with keys zero and seven. The sparse schedule uses masks 98, 134, 76, 152 and 48. It attains minimum distance two at minimum cost for eight length-five words. With a zero word, seven others must weigh at least two. Otherwise, $s$ words of weight one leave at most $binom(5-s,2)$ weight-two words, which must avoid singleton positions. Total weight is at least $24-2s-binom(5-s,2) >= 14$ for $0 <= s <= 5$.
