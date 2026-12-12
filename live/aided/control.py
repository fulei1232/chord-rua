"""Operate a batch of 24 worlds with the focus policy."""
import json
import subprocess
from inference import Policy

# Parsed in world order. The end pairs span AB and GH. FACE and FEED share EF.
GOALS = """AH BDE ACEG DF FGH ABGH BG CEH
           CDEF AF BCD BDFH CF ACE ACDG DE
           BGH ADEH EF BCE BDEG EG ADH ABDF""".split()


def send(actions):
    assert len(actions) == 24 and all(0 < x < 256 and 1 <= x.bit_count() <= 4 for x in actions)
    print('keys', actions, flush=True)
    result = subprocess.run(['./turn', json.dumps(actions)], text=True,
                            stdout=subprocess.PIPE, check=True)
    print(result.stdout, flush=True)
    return result.stdout


def main():
    goals = [sum(1 << 'ABCDEFGH'.index(c) for c in group) for group in GOALS]
    print('goals', goals)
    policies = [Policy('focus', goal, flip=.03, erase=.35) for goal in goals]
    budget = [0] * 24
    # The file is exclusive to keep accepted turns from being replayed.
    with open('answers.jsonl', 'x', encoding='utf8') as record:
        for t in range(5):
            actions = [policy.probe() for policy in policies]
            budget = [b + mask.bit_count() for b, mask in zip(budget, actions)]
            assert max(budget) <= 14
            result = send(actions)
            print(json.dumps([actions, result]), file=record, flush=True)
            lamps = json.loads(result.splitlines()[0])
            assert len(lamps) == 24
            for policy, row in zip(policies, lamps):
                policy.observe([-1 if c == '?' else int(c) for c in row])
        # The final chord has a separate budget.
        final = [policy.decide()[0] for policy in policies]
        assert all(x.bit_count() == len(group) for x, group in zip(final, GOALS))
        print(json.dumps([final]), file=record, flush=True)
        send(final)


if __name__ == '__main__':
    main()
