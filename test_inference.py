"""Independent checks of coding, likelihoods, design scores and interfaces."""
import itertools
import math
import unittest

import numpy as np

import inference as inf

OBS = [[0, 0, 1, 0, 1, 0, 1, -1],
       [1, -1, 1, -1, 0, 0, -1, 1],
       [-1, -1, 0, 1, 1, 0, 0, 1]]


def history(method, goal=7):
    policy = inf.Policy(method, goal)
    for action, obs in zip(inf.BINARY, OBS):
        assert policy.probe() == action
        policy.observe(obs)
    return policy


def min_distance(masks):
    words = [sum(((a >> j) & 1) << t for t, a in enumerate(masks))
             for j in range(8)]
    return min((u ^ v).bit_count() for u, v in itertools.combinations(words, 2))


class TestPolicies(unittest.TestCase):
    def test_noiseless_permutation(self):
        wiring = [1, 6, 5, 7, 2, 0, 3, 4]
        truth = sum(1 << wiring[j] for j in (0, 2, 5))
        for m in inf.METHODS:
            with self.subTest(method=m):
                policy = inf.Policy(m, 37, seed=9, flip=0, erase=0)
                for _ in range({"serial": 7, "sparse": 5, "random": 35}.get(m, 3)):
                    a = policy.probe()
                    self.assertIsInstance(a, int)
                    self.assertEqual(a, policy.probe())
                    policy.observe([(a >> k) & 1 for k in wiring])
                self.assertEqual(policy.map_estimate(), wiring)
                self.assertEqual(policy.decide(), (truth, 1.))

    def test_erasure_and_budget(self):
        for m in inf.METHODS:
            policy = inf.Policy(m, 135, erase=1)
            total = 0
            for _ in range(5):
                a = policy.probe()
                self.assertTrue(0 < a < 256 and 1 <= a.bit_count() <= 4)
                total += a.bit_count()
                policy.observe([-1] * 8)
            chord, confidence = policy.decide()
            self.assertEqual(chord.bit_count(), 4)
            expected = 24 / 8**4 if m == "independent" else 1/70
            self.assertAlmostEqual(confidence, expected)
            if m in ("focus", "fullsingle", "entsingle", "fixedsingle", "sparse"):
                self.assertEqual(total, 14)
        self.assertEqual([a.bit_count() for a in inf.SPARSE], [3, 3, 3, 3, 2])
        self.assertEqual(min_distance(inf.SPARSE), 2)
        self.assertEqual(min_distance(inf.ECC[:4]), 2)
        self.assertEqual(min_distance(inf.ECC), 4)
        self.assertEqual(len(set(inf.ACTIONS)), 35)

    def test_permutation_likelihood(self):
        # Independent enumeration uses products of channel probabilities,
        # without any response lookup tables or mismatch-count transforms.
        joint = np.zeros(256)
        for h in itertools.permutations(range(8)):
            w = 1.
            for a, obs in zip(inf.BINARY, OBS):
                for key, y in zip(h, obs):
                    if y >= 0:
                        w *= .98 if y == ((a >> key) & 1) else .02
            joint[sum(1 << k for k in h[:3])] += w
        joint /= joint.sum()
        active, whole = history("active"), history("map")
        decision, conf = active.decide()
        other, other_conf = whole.decide()
        self.assertEqual(decision, joint.argmax())
        self.assertAlmostEqual(conf, joint[decision], places=12)
        self.assertEqual(other, sum(1 << k for k in whole.map_estimate()[:3]))
        self.assertAlmostEqual(other_conf, joint[other], places=12)
        self.assertGreater(conf, other_conf)
        self.assertEqual(active.probe(), whole.probe())

    def test_independent_likelihood(self):
        policy = history("independent")
        p = []
        for lamp in range(8):
            row = np.array([math.prod(.98 if y[lamp] == ((a >> k) & 1) else .02
                                      for a, y in zip(inf.BINARY, OBS)
                                      if y[lamp] >= 0) for k in range(8)])
            p.append(row / row.sum())
        self.assertEqual(policy.map_estimate(), np.argmax(p, axis=1).tolist())
        mass = np.zeros(256)
        for h in itertools.permutations(range(8), 3):
            mass[sum(1 << k for k in h)] += math.prod(p[j][k] for j, k in enumerate(h))
        mask, conf = policy.decide()
        self.assertAlmostEqual(conf, mass[mask])
        self.assertAlmostEqual(conf, mass.max())
        self.assertLess(mass.sum(), 1.)

    def test_overlap_against_enumeration(self):
        for f, e in ((.02, .22), (.03, .35), (.1, 0.), (.5, .9)):
            table = inf._overlap(f, e)
            for d in (0, 2, 4, 6, 8):
                outcomes = np.array(list(itertools.product([0, 1, 2], repeat=d)), dtype=int)
                q = np.array([(1-e)*(1-f), (1-e)*f, e])
                z = np.array([(1-e)*f, (1-e)*(1-f), e])
                l0 = q[outcomes].prod(axis=1)
                l1 = z[outcomes].prod(axis=1)
                for gap in range(9):
                    error = np.minimum(l0 * ((1-f)/f)**gap, l1).sum()
                    self.assertAlmostEqual(table[gap, d], error, places=12)

    def test_singleton_design(self):
        # Every pair predicts either the same lit lamp or two distinct ones.
        for method in ("focus", "fullsingle"):
            p = history(method)
            idx = sorted(range(len(inf.H)), key=p._errors.__getitem__)[:64]
            w = p._posterior()
            loss = np.zeros(8)
            for i, j in itertools.combinations(idx, 2):
                if method == "focus" and set(inf.H[i, :3]) == set(inf.H[j, :3]):
                    continue
                q = [.98*.78, .02*.78, .22]
                r = [q[1], q[0], q[2]]
                diff = sum(min(w[i]*q[x]*r[y], w[j]*r[x]*q[y])
                           for x, y in itertools.product(range(3), repeat=2))
                same = np.argsort(inf.H[i]) == np.argsort(inf.H[j])
                loss += np.where(same, min(w[i], w[j]), diff)
            self.assertAlmostEqual(loss[p.probe().bit_length()-1], loss.min())

    def test_marginal_entropy(self):
        for name, actions in (("entropy", inf.ACTIONS), ("entsingle", inf.SINGLES)):
            p = history(name)
            w = p._posterior()
            scores = []
            for a in actions:
                q = .02 + .96 * (w @ ((a >> inf.H) & 1))
                scores.append(-np.sum(q*np.log(q) + (1-q)*np.log(1-q)))
            self.assertAlmostEqual(scores[list(actions).index(p.probe())], max(scores))

    def test_errors(self):
        p = inf.Policy("serial", 3)
        with self.assertRaises(RuntimeError):
            p.observe(OBS[0])
        p.probe()
        with self.assertRaises(ValueError):
            p.observe([2] * 8)
        for _ in range(7):
            p.probe()
            p.observe([-1] * 8)
        with self.assertRaises(ValueError):
            p.probe()
        for bad in (0, 255, -3, 256):
            with self.assertRaises(ValueError):
                inf.Policy("active", bad)


if __name__ == "__main__":
    unittest.main()
