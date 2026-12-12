"""Design probes from the agent's saved turn responses, then choose a chord."""
import itertools, json, sys
from pathlib import Path
import numpy as np
from scipy.special import entr
from functools import lru_cache

goals = "AH BDE ACEG DF FGH ABGH BG CEH CDEF AF BCD BDFH CF ACE ACDG DE BGH ADEH EF BCE BDEG EG ADH ABDF".split()
# Rows correspond to assignments, columns to lamps. Store one key bit per cell.
keybits = np.left_shift(1, np.array(list(itertools.permutations(range(8))), dtype=np.uint8))
bits = 1 << np.arange(8)
masks = np.arange(256)
as_bits = (masks[:,None] & bits) != 0
sizes = as_bits.sum(1)

@lru_cache(None)
def patterns(m):
    """For each assignment, encode the lamps lit by m as a bitmask."""
    return np.sum(((keybits & m) != 0) * bits, axis=1, dtype=np.uint8)

@lru_cache(None)
def channel(size,exact):
    """Likelihood of every possible ternary reading, in lamp-mask order."""
    lit = as_bits[sizes==size]
    y = np.array(list(itertools.product([0,1,2],repeat=8)),dtype=np.uint8)
    prob = np.ones((len(lit),len(y)),dtype=np.float64 if exact else np.float32)
    for j in range(8):
        prob *= np.where(y[None,:,j]==2, .35,
                         np.where(lit[:,j,None]==y[None,:,j], .65*.97,.65*.03))
    return prob

def choose(goal, actions, obs):
    # First two probes have size 3 and overlap on one key, partitioning
    # the keys into groups of 1, 2, 2, 3.
    if len(actions)<2:
        return [7,25][len(actions)],0.
    # Update all 8! weights exactly. Erasures have constant likelihood.
    errors = np.zeros(len(keybits),dtype=int)
    for a,y in zip(actions,obs):
        known = sum(1<<j for j,x in enumerate(y) if x!='?')
        value = sum(1<<j for j,x in enumerate(y) if x=='1')
        errors += sizes[(patterns(a)^value)&known]
    weight = (.03/.97)**errors
    weight /= weight.sum()
    answers = keybits[:,[ord(c)-65 for c in goal]].sum(axis=1,dtype=int)
    post = np.bincount(answers,weight,minlength=256)
    if len(actions)==5:
        return int(post.argmax()),post.max()
    # Collapse identical keys under prior action histories to skip symmetric tests.
    history = np.array(actions)
    classes = np.unique((history[:,None] & bits)>0,axis=1,return_inverse=True)[1].ravel()
    seen = set()
    # Use three presses for turn 3, two or three for turn 4. Spend any
    # remaining budget on turn 5 only if useful.
    budget = 14-sum(a.bit_count() for a in actions)
    feasible = {2:[3],3:[2,3],4:list(range(1,budget+1))}[len(actions)]
    group = np.cumsum(sizes==len(goal))-1
    group_id = group[answers]
    n = (sizes==len(goal)).sum()
    best = (-np.inf,None)
    for m in range(1,256):
        size=m.bit_count()
        if size not in feasible:
            continue
        signature=tuple(sorted(classes[as_bits[m]]))
        if signature in seen:
            continue
        seen.add(signature)
        exact = len(actions)==4
        prob = channel(size,exact)
        k = len(prob)
        index = (np.cumsum(sizes==size)-1)[patterns(m)]
        joint = np.bincount(group_id*k+index,weight,minlength=n*k).reshape(n,k)
        # Earlier turns omit low-mass rows/columns for speed.
        cutoff = 0 if exact else 1e-7
        rows = joint.sum(1)>cutoff
        cols = joint.sum(0)>cutoff
        cross = joint[rows][:,cols].astype(prob.dtype) @ prob[cols]
        accuracy = cross.max(axis=0).sum()
        if len(actions)==4:
            merit = accuracy
        else:
            h_obs = entr(cross.sum(0)).sum()
            # Information on target chord and entire permutation, with a
            # one-step expected success bonus closer to the terminal turn.
            info = h_obs - entr(cross).sum() + entr(post).sum()
            if len(actions)==2:
                merit = info + .55*h_obs
            else:
                merit = info + .18*h_obs + 1.5*accuracy - .09*(size-2)
        if merit>best[0]:
            best=(merit,m)
    return best[1],post.max()

def main(turn):
    def get_history(name):
        return [json.loads(Path(f'{name}{i}.txt').read_text()) for i in range(1,turn)]
    actions,reads = get_history('act'),get_history('obs')
    assert all(len(row)==24 for row in actions+reads)
    assert all(len(y)==8 and set(y)<=set('01?') for row in reads for y in row)
    result=[]
    for goal,a,y in zip(goals,zip(*actions),zip(*reads)):
        m,p=choose(goal,a,y)
        assert 1<=m.bit_count()<=4
        assert turn==6 or sum(x.bit_count() for x in a)+m.bit_count()<=14
        result.append(m)
        print(goal, m, round(p,4),flush=True)
    assert len(result)==24
    Path(f'act{turn}.txt').write_text(json.dumps(result)+'\n')
    print(result)
if __name__=='__main__':
    main(int(sys.argv[1]))
