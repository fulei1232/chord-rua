"""Recompute both sessions' action choices from the recorded observations."""
import json
from pathlib import Path
from live.raw.choose import choose,goals
from live.aided.control import GOALS
from arena import worlds
from inference import Policy

def verify():
    assert GOALS==goals
    for session in ('raw','aided'):
        log=json.loads((Path('live')/session/'log.json').read_text())
        assert len(log)==6
        for i,(_,goal) in enumerate(worlds()):
            assert goal==sum(1<<(ord(c)-65) for c in goals[i])
            p=Policy('focus',goal,flip=.03,erase=.35)
            actions=[];readings=[]
            for t,row in enumerate(log):
                if session=='raw':
                    a=choose(goals[i],actions,readings)[0]
                else:
                    a=p.probe() if t<5 else p.decide()[0]
                assert row['actions'][i]==a,(session,i,t)
                if t<5:
                    actions.append(a);readings.append(row['return'][i])
                    if session=='aided':
                        p.observe([-1 if x=='?' else int(x) for x in readings[-1]])
            assert sum(a.bit_count() for a in actions)<=14
        print(session,'verified 144 actions, successes',sum(d['success'] for d in log[-1]['return']))
if __name__=='__main__':verify()
