"""Render the exact trajectory, with a visual-only cabinet and a lamp readout overlay."""
import os
os.environ.setdefault('MUJOCO_GL','egl')
import sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import mujoco as mj
from panel import Panel,bits,pack,FIRE
from evaluate import run,problem
from inference import Policy

AMBER=(255,183,73)
TEAL=(70,224,193)
WHITE=(239,244,248)
MUTED=(169,187,205)
INK=(8,21,35)
RED=(253,128,119)
def font(size,bold=False,mono=False):
    name='DejaVuSans'+('Mono' if mono else '')+('-Bold' if bold else '')+'.ttf'
    return ImageFont.truetype(name,size)

def cube(scene,pos,half,color):
    geom=scene.geoms[scene.ngeom]
    mj.mjv_initGeom(geom,mj.mjtGeom.mjGEOM_BOX,np.array(half,dtype=float),np.array(pos,dtype=float),
                    np.eye(3).flatten(),np.array([*color,1],np.float32))
    scene.ngeom+=1

def render_view(r,p,kind,angle=0,lights="00000000"):
    camera=mj.MjvCamera()
    if kind==0: look,dist,az,el=[.26,0,.997],1.14,151,-27
    if kind==1: look,dist,az,el=[.467,0,.88],.456,176,-41
    if kind==2: look,dist,az,el=[.456,.14,.89],.228,157,-15
    if kind==3: look,dist,az,el=[.453,-.14,.89],.228,202,-16
    camera.lookat[:]=look
    camera.distance=dist
    camera.azimuth=az+angle
    camera.elevation=el
    opt=mj.MjvOption()
    opt.sitegroup[:]=0
    opt.geomgroup[1]=1
    r.update_scene(p.d,camera,scene_option=opt)
    sc=r.scene
    sc.flags[mj.mjtRndFlag.mjRND_SKYBOX]=0
    sc.flags[mj.mjtRndFlag.mjRND_SHADOW]=0
    cube(sc,[.58,0,.775],[.24,.46,.05],[.12,.17,.23])
    for y in [-.14,.14]:
        cube(sc,[.488,y,.843],[.065,.054,.018],[.20,.30,.37])
        cube(sc,[.488,y,.846],[.066,.055,.0012],[.12,.8,.7])
        for i in range(8):
            pos=p.d.body('key'+str(i)).xpos
            if pos[1]*y>0:
                cube(sc,[*pos[:2],pos[2]-.019],[.010,.004,.015],[.44,.53,.60])
    for i in range(8):
        color={"1":[.22,.95,.76],"0":[.14,.20,.26],"?":[.55,.49,.74]}[lights[i]]
        cube(sc,[.585,-.1575+.045*i,.831],[.017,.017,.006],color)
    cube(sc,[0,0,-.065],[20,20,.012],[.14,.20,.26])
    cube(sc,[-1.2,0,1],[.02,20,5],[.12,.17,.22])
    return Image.fromarray(r.render())

def prepare(p):
    p.m.vis.headlight.ambient[:]=[.28,.30,.34]
    p.m.vis.headlight.diffuse[:]=[.4,.38,.34]
    p.m.light_diffuse[:]=[[.31,.33,.36],[.29,.27,.25]]
    p.m.light_dir[:]=[[-.5,.2,-.8],[.35,.4,-.9]]
    p.m.light_castshadow[:]=[False,True]

def letters(mask):
    return '  '.join(c for j,c in enumerate('ABCDEFGH') if mask>>j&1)
def dotgrid(g,x,y,row,step=43):
    for j,c in enumerate(row):
        color={'1':TEAL,'0':(42,61,79),'?':(179,157,229),'.':(22,41,57)}[c]
        a=x+step*j
        g.rounded_rectangle((a,y,a+32,y+32),6,fill=color)
        if c=='?': g.text((a+16,y+16),'?',fill=INK,font=font(19,True),anchor='mm')
def display(text,x,y,s,g,c=WHITE,b=False,mono=False):
    g.text((x,y),text,font=font(s,b,mono),fill=c,anchor='lt')

class Recorder:
    def __init__(self,r,stream,row):
        self.r=r;self.stream=stream;self.row=row;self.lights='00000000'
        self.meter=Policy('active',row['goal'],flip=.03,erase=.35)
        self.confidence=self.meter.decide()[1]
        self.records=[]
    def action(self,i,a,goal,h):
        self.i=i;self.a=a;self.goal=goal
        if i<5: assert a==self.meter.probe()
    def __call__(self,p,n,deep):
        i=self.i
        if n==79:
            if deep:
                self.lights=''.join(str(int(b)) for b in bits(self.row['final']))
            else:
                self.lights=self.row['readings'].split('.')[i]
                self.records.append(self.lights)
                self.meter.observe([-1 if x=='?' else int(x) for x in self.lights])
                self.confidence=self.meter.decide()[1]
        if n%4!=3: return
        view=[0,1,2,3,1,1][i] if self.row['success'] else [0,2,1,3,1,1][i]
        frame=Image.new('RGB',(1440,810),INK)
        picture=render_view(self.r,p,view,(n-70)*.038 if view==0 else 0,self.lights)
        frame.paste(picture,(30,110))
        g=ImageDraw.Draw(frame)
        def label(t,x,y,s=22,c=WHITE,b=False,mo=False): display(t,x,y,s,g,c,b,mo)
        label('ChordRUA',30,30,36,WHITE,True)
        label('OMNI  /  REVO2      •      MUJOCO SIMULATION',278,43,17,MUTED,False,True)
        label('TRIAL  '+str(self.row['seed']),1190,41,21,TEAL,True,True)
        g.line((30,89,1410,89),fill=(50,72,91),width=2)
        label('REQUESTED LAMPS',1035,115,17,MUTED,True,True)
        label(letters(self.goal),1035,152,36,WHITE,True)
        label('PANEL READINGS',1035,238,17,MUTED,True,True)
        for j in range(8):label(chr(65+j),1044+j*43,278,17,MUTED,True,True)
        for k in range(5):
            dotgrid(g,1035,309+k*43,self.records[k] if k<len(self.records) else '.'*8)
        label('ON',1035,537,16,TEAL,True,True)
        label('OFF',1113,537,16,MUTED,True,True)
        label('?  MISSING',1201,537,16,(179,157,229),True,True)
        label('CHORD CONFIDENCE',1035,599,17,MUTED,True,True)
        label(f'{100*self.confidence:.1f}%',1035,631,32,WHITE,True)
        g.rectangle((1035,687,1368,693),fill=(34,56,74))
        g.rectangle((1035,687,1035+333*self.confidence,693),fill=TEAL)
        final=deep and n==79
        title=f'Probe {i+1} of 5' if not deep else 'Commit'
        label(title,30,686,27,AMBER,True)
        keys='  '.join(str(j) for j in range(8) if self.a>>j&1)
        label('Keys   '+keys,275,689,22,WHITE,True,True)
        if final:
            ok=self.row['success']
            label('Match' if ok else 'Miss',636,688,24,TEAL if ok else RED,True)
            label(letters(self.row['final']),774,689,22,WHITE,True)
        else:label('Shallow press' if not deep else 'Deep press',720,690,20,MUTED)
        label('4× slow motion   /   Hold frames at readout   /   Active policy   /   Key indices 0 to 7',30,759,17,MUTED,False,True)
        if final and self.row['success']:
            frame.save('docs/trace.jpg',quality=95)
            picture.save('docs/hands.jpg',quality=96)
        if n==79 and i==0 and self.row['success']:
            picture.save('docs/omni.jpg',quality=97)
        copies=1
        if n==3 and i==0: copies=29
        if n==79: copies=55 if deep else 12
        self.stream.write(frame.tobytes()*copies)

def film():
    import csv,gzip
    p=Panel('omni')
    prepare(p)
    with gzip.open('results/main.csv.gz','rt') as f:
        examples=[r for r in csv.DictReader(f) if r['method']=='active' and r['seed'] in ('10000','10009')]
    ff=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1440x810','-r','25',
                         '-i','-','-an','-c:v','libx264','-threads','4','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','docs/chordrua.mp4'],stdin=subprocess.PIPE)
    with mj.Renderer(p.m,height=540,width=960) as r:
        for e in examples:
            row={k:int(v) if k in ['seed','goal','final','success'] else v for k,v in e.items()}
            story=Recorder(r,ff.stdin,row)
            got=run(p,'main',row['seed'],'active',story)
            assert all(str(got[k])==e[k] for k in ['probes','readings','final','success','guess'])
            print('reproduced',row['seed'],flush=True)
    ff.stdin.close()
    if ff.wait(): raise RuntimeError('ffmpeg failed')

if __name__=='__main__': film()
