"""Two-hand, eight-key MuJoCo apparatus. No robot model or simulated truth enters the policy."""
import os
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj

FINGERS = [f'{h}_{f}' for h in ('left','right') for f in ('index','middle','ring','pinky')]
# Offline palm-down IK solution, base height 820 mm, wrists over the key banks.
LEFT = np.array([-.548458,.073318,-.509536,-1.125283,-1.065797,.400003,.090897])
ARM = np.r_[LEFT, LEFT*[1,-1,-1,1,-1,1,-1]]
XY = np.array([(.483,s*.110) if j==0 else (.495,s*.130) if j==1 else
               (.492,s*.150) if j==2 else (.477,s*.170) for s in (1,-1) for j in range(4)])
Z0=.889
SHALLOW=np.tile([.148,.129,.14,.19],2)
DEEP=np.tile([.335,.29,.30,.395],2)
ON, FIRE=.003,.012
STEP=.0025

def bits(mask):
    return np.array([(int(mask)>>i)&1 for i in range(8)],bool)

def pack(b):
    return sum(int(x)<<i for i,x in enumerate(b))

def _omni(path):
    root=ET.parse(path).getroot()
    comp=root.find('compiler')
    comp.set('meshdir',str((Path(path).parent/comp.get('meshdir','.')).resolve()))
    # Fixed pelvis, legs, waist and head. Preserve the 14 arm joints, hand couplings and force limits.
    for tag in ['sensor','keyframe','contact']:
        for child in root.findall(tag):
            root.remove(child)
    world=root.find('worldbody')
    for b in world.iter('body'):
        b.set('gravcomp','1')
        for j in b.findall('joint'):
            if not j.get('name').startswith(('left_','right_','shoulder_','elbow_','wrist_')):
                b.remove(j)
        for g in b.findall('geom'):
            # Preserve original hand collision meshes, allow finger/key contacts only.
            collides=b.get('name','').startswith(tuple(FINGERS)) and g.get('contype','1')!='0'
            g.set('contype','1' if collides else '0')
            g.set('conaffinity','0')
            g.set('friction','.55 .002 .0001')
            g.set('condim','3')
            g.set('solref','.006 1')
    for g in world.findall('geom'):
        world.remove(g)
    for act in list(root.find('actuator')):
        name=act.get('joint')
        if not name.startswith(('left_','right_','shoulder_','elbow_','wrist_')):
            root.find('actuator').remove(act)
            continue
        hand=name.startswith(('left_','right_'))
        act.set('kp','6' if hand else '900')
        act.set('kv','.09' if hand else '18')
    return root

def _open():
    """Portable two-bank articulated test fixture. Original geometry in SI units."""
    root=ET.fromstring('<mujoco><compiler angle="radian"/><option/><visual/><worldbody/><equality/><actuator/></mujoco>')
    w=root.find('worldbody')
    for i,(x,y) in enumerate(XY):
        name=FINGERS[i]
        base=ET.SubElement(w,'body',name=name+'_mount',pos=f'{x-.056} {y} .903')
        ET.SubElement(base,'geom',type='box',size='.047 .008 .012',pos='-.047 0 0',contype='0',conaffinity='0',rgba='.16 .22 .28 1')
        for k,seg in enumerate(('proximal','distal')):
            bone=name+'_'+seg
            base=ET.SubElement(base,'body',name=bone+'_link',pos='.032 0 0' if k else '0 0 0',gravcomp='1')
            ET.SubElement(base,'joint',name=bone+'_joint',type='hinge',axis='0 1 0',range='0 1.41',armature='.0001')
            ET.SubElement(base,'geom',type='capsule',fromto='0 0 0 .031 0 0',size='.006',mass='.012',
                          contype='1',conaffinity='0',friction='.55 .002 .0001',solref='.006 1',rgba='.84 .87 .91 1')
        ET.SubElement(root.find('equality'),'joint',joint1=name+'_distal_joint',joint2=name+'_proximal_joint',
                      polycoef='0 1.155 0 0 0',solref='.005 1')
        ET.SubElement(root.find('actuator'),'position',name=name+'_proximal_joint',joint=name+'_proximal_joint',
                      kp='6',kv='.09',ctrlrange='0 1.41',forcerange='-2 2')
    return root

def build(robot='open'):
    if robot not in ('open','omni'):
        raise ValueError('robot must be open or omni')
    root=_open() if robot=='open' else _omni(os.environ['OMNI_XML'])
    root.find('option').attrib.update(timestep=str(STEP),integrator='implicitfast',iterations='25')
    w=root.find('worldbody')
    for i,(x,y) in enumerate(XY):
        key=ET.SubElement(w,'body',name=f'key{i}',pos=f'{x} {y} {Z0-.005}',gravcomp='1')
        ET.SubElement(key,'joint',name=f'k{i}',type='slide',axis='0 0 -1',range='0 .023',limited='true',
                      stiffness='42',damping='1.4',solreflimit='.005 1')
        ET.SubElement(key,'geom',name=f'cap{i}',type='box',size='.022 .0075 .005',mass='.02',
                      contype='2',conaffinity='1',condim='3',friction='.55 .002 .0001',solref='.006 1',rgba='.95 .53 .12 1')
    v=root.find('visual')
    for tag in ['global','quality','map']:
        for c in v.findall(tag):
            v.remove(c)
    ET.SubElement(v,'global',offwidth='1280',offheight='960')
    ET.SubElement(v,'quality',shadowsize='1536',offsamples='2')
    ET.SubElement(v,'map',znear='.002')
    return mj.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))

class Panel:
    """An episode is continuous, including returns to neutral between probes."""
    def __init__(self,robot='open'):
        self.robot=robot
        m=self.m=build(robot)
        self.d=mj.MjData(m)
        self.f=np.array([m.actuator(n+'_proximal_joint').id for n in FINGERS])
        self.fq=m.jnt_qposadr[m.actuator_trnid[self.f,0]]
        self.touch=np.full(m.ngeom,8,dtype=int)
        for j in range(m.ngeom):
            for i,name in enumerate(FINGERS):
                if m.body(m.geom_bodyid[j]).name.startswith(name+'_'):
                    self.touch[j]=i
        self.keys=np.array([m.joint(f'k{i}').id for i in range(8)])
        self.cap=m.jnt_bodyid[self.keys]
        self.kq=m.jnt_qposadr[self.keys]
        self.shallow=SHALLOW if robot=='omni' else np.full(8,.18)
        self.deep=DEEP if robot=='omni' else np.full(8,.34)
        self.reset(0)

    def reset(self,seed,shift=1.0):
        m,d=self.m,self.d
        r=np.random.default_rng([int(seed),101])
        u=lambda n:r.uniform(-1,1,n)*shift
        m.body_pos[self.cap,:2]=XY+u((8,2))*[.001,.0007]
        m.body_pos[self.cap,2]=Z0-.005+u(8)*.00085
        m.jnt_stiffness[self.keys]=42+u(8)*10
        m.dof_damping[m.jnt_dofadr[self.keys]]=1.4+u(8)*.22
        self.gain=1+u(8)*.045
        mj.mj_resetData(m,d)
        if self.robot=='omni':
            for act in range(m.nu):
                j=m.actuator_trnid[act,0]
                if m.joint(j).name.startswith(('shoulder','elbow','wrist')):
                    d.qpos[m.jnt_qposadr[j]]=d.ctrl[act]=ARM[act]
        mj.mj_forward(m,d)
        self.hook=None

    def play(self,mask,deep=False,guard=True):
        """Contact, 100 ms ramp, 100 ms hold, then 150 ms release except at commit."""
        if not (0<int(mask)<256) or int(mask).bit_count()>4:
            raise ValueError('one to four active fingers required')
        m,d=self.m,self.d
        y=bits(mask)*(self.deep if deep else self.shallow)
        # The simulated tactile switch exposes only which finger touched, never lamp identity.
        # Clip the nominal command based on the first contact encoder reading.
        unseen=np.ones(9,bool)
        delta=np.tile([.084,.074,.078,.095],2) if self.robot=='omni' else np.full(8,.075)
        path=[]
        for n,v in enumerate(PROFILE[:80 if deep else 140]):
            d.ctrl[self.f]=y*v*self.gain
            mj.mj_step(m,d)
            if guard and not deep and n<40 and d.ncon:
                ids=self.touch[d.contact.geom.ravel()]
                new=ids[unseen[ids] & (ids<8)]
                if len(new):
                    unseen[new]=False
                    y[new]=np.minimum(y[new],d.qpos[self.fq[new]]+delta[new])
            path.append(d.qpos[self.kq])
            if self.hook is not None:
                self.hook(self,n,deep)
        trace=np.array(path)
        if d.warning.number.any() or not np.isfinite(trace).all():
            raise ArithmeticError('MuJoCo warning or nonfinite key motion')
        # Same 50 ms measurement interval for every method and task.
        return trace[60:80].mean(0),trace.max(0),trace

PROFILE=np.r_[.5-.5*np.cos(np.linspace(0,np.pi,40)),np.ones(40),.5+.5*np.cos(np.linspace(0,np.pi,40)),np.zeros(20)]
