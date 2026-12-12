"""Bayesian policies for the eight-key ChordRUA simulator. Requires NumPy >=2.

All masks use bit 0 for key/lamp 0. A hypothesis h maps each lamp j to its
driving key h[j]. The policy receives no simulator state or true mapping.
"""
from functools import lru_cache
from itertools import permutations, product
from operator import index

import numpy as np

METHODS = ("serial", "random", "binary", "ecc", "independent",
           "entropy", "agnostic", "map", "active", "focus", "fullsingle",
           "entsingle", "fixedsingle", "sparse")
BINARY = (0xAA, 0xCC, 0xF0)
ECC = BINARY + (0x96, 0x66, 0x5A, 0x3C)  # XOR of 123, 12, 13, 23
# One balanced representative per complementary pair. Prefer ECC masks on ties.
ACTIONS = np.array((*ECC, *(a for a in range(2, 256, 2)
                            if a.bit_count() == 4 and a not in ECC)), np.uint8)
SINGLES = 1 << np.arange(8, dtype=np.uint8)
FIXED = (0, 7, 1, 6, 2, 5, 3, 4)
# Key codewords (positions of ones) are (), 01, 12, 23, 34, 04, 02, 13.
SPARSE = (0x62, 0x86, 0x4C, 0x98, 0x30)
CAP = 64
BITS = np.arange(8, dtype=np.uint8)
H = np.array(list(permutations(range(8))), dtype=np.uint8)


def _tables():
    """Pack each hypothesis's noiseless probe outcomes and goal preimages."""
    response = np.zeros((256, len(H)), dtype=np.uint8)
    preimage = np.zeros_like(response)
    for j in range(8):
        response[1 << j] = (H == j).astype(np.uint8) @ (1 << BITS)
        preimage[1 << j] = 1 << H[:, j]
    for mask in range(1, 256):
        lo = mask & -mask
        if mask != lo:
            response[mask] = response[mask ^ lo] | response[lo]
            preimage[mask] = preimage[mask ^ lo] | preimage[lo]
    return response, preimage


_RESPONSE, _PREIMAGE = _tables()
_BALANCED = _RESPONSE[ACTIONS].T.copy()
_SINGLE = _RESPONSE[SINGLES].T.copy()
_KEY_BY_LAMP = H.T.copy()
_LEFT, _RIGHT = np.triu_indices(CAP, 1)


@lru_cache(maxsize=32)
def _overlap(flip, erase):
    """Two-hypothesis Bayes error divided by the smaller prior mass.

    Rows give the log-likelihood gap in mismatch counts (clipped at 8).
    Columns give the number of differing lamps. The larger mass is 1/r**gap
    times the smaller, for r=flip/(1-flip). Equal bits cancel on summation.
    """
    tab = np.ones((9, 9))
    # On a differing bit, seeing the less probable state's prediction shifts
    # the gap by -1. Under that state this happens with probability (1-e)(1-f).
    r = flip / (1 - flip)
    p = np.array([1.])
    for d in range(1, 9):
        p = np.convolve(p, [(1 - erase) * (1 - flip), erase, (1 - erase) * flip])
        for gap in range(d):
            # s is #observed bits favoring the smaller state minus #opposing.
            s = np.arange(d, -d-1, -1)
            tab[gap, d] = p @ (r ** np.maximum(s - gap, 0))
    return tab


def _adaptive(errors, groups, r, overlap, preferred, actions, responses):
    """Minimize a truncated pairwise upper bound on next-step Bayes error."""
    subset = np.argsort(errors, kind="stable")[:CAP]
    counts = errors[subset]
    left, right = _LEFT, _RIGHT
    if groups is not None:
        g = groups[subset]
        keep = g[left] != g[right]
        left, right = left[keep], right[keep]
    if not len(right):
        return preferred
    # The sorting guarantees left has at least as much mass as right.
    w = r ** (counts[right] - counts[0])
    gap = np.minimum(counts[right] - counts[left], 8)
    z = responses[subset]
    d = np.bitwise_count(z[left] ^ z[right])
    risk = w @ overlap[gap[:, None], d]
    return _argmin(risk, preferred, actions)


def _argmin(loss, preferred, actions):
    ties = actions[loss <= loss.min() + 1e-12 * max(1., loss.max())]
    return preferred if preferred in ties else int(ties[0])


def _predict(weights, actions):
    """Marginal probabilities of each lamp being on under each action."""
    lamp_key = np.array([np.bincount(row, weights, minlength=8)
                         for row in _KEY_BY_LAMP])
    return ((actions[:, None] >> BITS) & 1) @ lamp_key.T


@lru_cache(maxsize=4)
def _tuples(k):
    assignments = np.array(list(product(range(8), repeat=k)), dtype=np.uint8).T
    masks = np.bitwise_or.reduce(1 << assignments, axis=0)
    return assignments, masks


class Policy:
    """Alternate probe() and observe(obs). decide() does not consume a probe."""

    def __init__(self, method, goal, seed=0, flip=0.02, erase=0.22):
        self.method = method
        self.goal = index(goal)
        if method not in METHODS:
            raise ValueError(f"unknown method {method!r}")
        if not (0 < self.goal < 256 and self.goal.bit_count() <= 4):
            raise ValueError("goal must contain 1 to 4 lamps")
        if not (0 <= flip <= .5 and 0 <= erase <= 1):
            raise ValueError("flip must be in [0,.5] and erase in [0,1]")
        self.flip, self.erase = float(flip), float(erase)
        self.r = self.flip / (1 - self.flip)
        self._groups = _PREIMAGE[self.goal]
        self._errors = np.zeros(len(H), np.uint16)
        self._single = np.zeros((8, 8), np.uint16)
        self._pending = None
        self._t = 0
        if method == "random":
            self._rng = np.random.default_rng(seed)

    def probe(self):
        """Issue the next mask, or return the outstanding one if called twice."""
        if self._pending is None:
            self._pending = int(self._choose())
        return self._pending

    def _choose(self):
        m, t = self.method, self._t
        if m == "serial":
            if t >= 7:
                raise ValueError("serial has only seven probes")
            return 1 << t
        if m == "random":
            if t % len(ACTIONS) == 0:
                self._order = self._rng.permutation(ACTIONS)
            return self._order[t % len(ACTIONS)]
        if m == "binary":
            return BINARY[t % 3]
        if m == "sparse":
            return SPARSE[t % 5]
        if m in ("ecc", "independent") or t < 3:
            return ECC[t % 7]
        if m in ("focus", "fullsingle", "entsingle", "fixedsingle"):
            actions, responses = SINGLES, _SINGLE
            preferred = 1 << FIXED[(t-3) % 8]
        else:
            actions, responses = ACTIONS, _BALANCED
            preferred = ECC[t % 7]
        if m == "fixedsingle":
            return preferred
        if self.erase == 1 or self.flip == .5:
            return preferred
        if m in ("entropy", "entsingle"):
            p = _predict(self._posterior(), actions)
            q = self.flip + (1 - 2 * self.flip) * p
            q = np.clip(q, 1e-15, 1-1e-15)
            neg_h = (q * np.log(q) + (1-q) * np.log1p(-q)).sum(axis=1)
            return _argmin(neg_h, preferred, actions)
        g = None if m in ("agnostic", "fullsingle") else self._groups
        return _adaptive(self._errors, g, self.r, _overlap(self.flip, self.erase),
                         preferred, actions, responses)

    def observe(self, obs):
        """Process one lamp-ordered vector. -1 is missing, 0 off and 1 on."""
        if self._pending is None:
            raise RuntimeError("call probe() before observe()")
        if len(obs) != 8 or any(v not in (-1, 0, 1) for v in obs):
            raise ValueError("provide eight lamp values from {-1,0,1}")
        mask = self._pending
        if self.method == "independent":
            y = np.asarray(obs)[:, None]
            self._single += (y >= 0) & (y != ((mask >> BITS) & 1))
        else:
            visible = sum(1 << i for i, v in enumerate(obs) if v != -1)
            on = sum(1 << i for i, v in enumerate(obs) if v == 1)
            self._errors += np.bitwise_count((_RESPONSE[mask] ^ on) & visible)
        self._t += 1
        self._pending = None

    def _posterior(self):
        counts = self._errors
        w = self.r ** (counts - counts.min())
        return w / w.sum()

    def _independent_decision(self):
        # The independent model admits collisions. Aggregate its actual mass
        # for each feasible k-key chord. Lost mass corresponds to collisions.
        lamps = [j for j in range(8) if self.goal & (1 << j)]
        e = self._single[lamps]
        p = self.r ** (e - e.min(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        k = len(lamps)
        assignments, masks = _tuples(k)
        w = np.prod(p[np.arange(k)[:, None], assignments], axis=0)
        keep = np.bitwise_count(masks) == k
        return np.bincount(masks[keep], w[keep], minlength=256)

    def decide(self):
        """Return a k-key chord and its probability under this policy's model."""
        if self.method == "independent":
            mass = self._independent_decision()
        else:
            mass = np.bincount(self._groups, self._posterior(), minlength=256)
        if self.method == "map":
            chord = int(self._groups[self._errors.argmin()])
        else:
            candidates = np.flatnonzero((mass >= mass.max() - 1e-14) &
                                        (np.bitwise_count(np.arange(256)) ==
                                         self.goal.bit_count()))
            chord = int(candidates[0])
        return chord, min(1., float(mass[chord]))

    def map_estimate(self):
        """MAP lamp→key assignments. Independent estimates may repeat keys."""
        if self.method == "independent":
            return self._single.argmin(axis=1).tolist()
        return H[self._errors.argmin()].tolist()
