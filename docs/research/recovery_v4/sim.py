"""Paired solver experiment. Physics and RGB share a clock and a scene."""
import os
for key in ['LP_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
os.environ['MUJOCO_GL']='egl'
os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
from concurrent.futures import ProcessPoolExecutor
import hashlib,json
from pathlib import Path
import numpy as np
import mujoco as mj
import cv2
cv2.setNumThreads(1)
W,H=128,72
CLOCK=np.arange(21)*100

def manifest():
    return [dict(family=f,seed=50000+f*100+j,role='development' if f<5 and j<60 else 'reserved',
        variants=[-2.2,0.,2.2]) for f in range(6) for j in range(80)]

def scene():
    lanes=''.join(f'<geom type="box" pos="{x} {y} .01" size="1 .07 .01" rgba=".9 .9 .8 1"/>' for x in range(0,81,6) for y in [-1.8,1.8])
    scenery=''.join(f'<geom type="box" pos="{x} {y} 2" size="1.6 1.5 {2+(x%3)*.45}" rgba=".5 .4 .3 1"/>' for x in range(5,91,9) for y in [-10,10])
    bodies=''
    for name in ['ego','target']:
        extras=('<site name="imu" size=".003"/><camera name="front" pos=".85 0 .81" xyaxes="0 -1 0 .09 0 1" fovy="58"/>'
            if name=='ego' else '''
            <geom name="roof" type="box" pos="0 0 .65" size="1.25 .81 .33" rgba=".15 .18 .21 1"/>
            <geom type="box" pos="-2.21 .64 .14" size=".015 .17 .09" rgba="1 .1 .1 1"/>
            <geom type="box" pos="-2.21 -.64 .14" size=".015 .17 .09" rgba="1 .1 .1 1"/>
            <geom type="box" pos="-2.21 0 -.09" size=".015 .19 .08" rgba=".9 .9 .9 1"/>''')
        bodies+=f'''<body name="{name}" pos="0 0 .64">
          <joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="hinge" axis="0 0 1"/>
          <inertial mass="1500" pos="0 0 0" diaginertia="600 2500 2700"/>
          <geom name="{name}" type="box" size="2.2 .92 .43" rgba=".3 .45 .75 1" contype="1" conaffinity="1" solref=".035 1" friction=".35 .002 .001"/>
          {extras}</body>'''
    return mj.MjModel.from_xml_string(f'''<mujoco>
      <option timestep=".005" gravity="0 0 0"/>
      <visual><quality offsamples="0" shadowsize="128"/><map znear=".0008" zfar="4"/></visual>
      <default><geom contype="0" conaffinity="0"/></default>
      <worldbody><light pos="0 0 20" directional="true" dir=".3 -.2 -1" castshadow="false"/>
      <geom type="plane" size="100 100 .1" rgba=".25 .26 .27 1"/>
      {lanes}{scenery}{bodies}</worldbody>
      <sensor><velocimeter site="imu"/><gyro site="imu"/></sensor></mujoco>''')

def setup(f,seed):
    r=np.random.default_rng(seed)
    speed=r.uniform(16,24); closing=r.uniform(5,10)
    force=r.uniform(4,8.5); lag=r.uniform(.28,.65); duration=r.uniform(.68,1.15)
    brake=r.uniform(3,6) if f==1 else 0.
    side=r.choice([-1,1])
    y=side*r.uniform(0,.9);lat=0.
    if f==2:y,lat=side*r.uniform(2.3,3.3),-side*r.uniform(1.3,2.1)
    if f==3:y=side*r.uniform(.5,1.5)
    if f==4:y,lat=side*r.uniform(3.3,5.3),-side*r.uniform(2.4,3.6)
    t=2.0
    gap=max(2.,closing*t-force*(duration-.12)*(t-lag-duration/2)+brake*1.2+r.uniform(-1.55,1.55))
    return (speed,closing,force,lag,duration,brake,y,lat,gap,side,r.uniform(.12,.88,3),r.uniform(49,65))

def episode(m,d,cam,f,seed,offset):
    u,delta,brake,lag,dur,b2,y,lat,gap,side,color,fov=setup(f,seed)
    mj.mj_resetData(m,d)
    m.geom('target').rgba[:3]=color
    m.cam_fovy[0]=fov
    d.qpos[:]=[0,0,0,4.4+gap+offset,y,np.arctan2(lat,u-delta)]
    d.qvel[:]=[u,0,0,u-delta,lat,0]
    first=-1; impulse=0.; imgs=[];kin=[];times=[]
    force=np.zeros(6)
    for k in range(401):
        t=k*.005
        a=brake*np.clip(min(t-lag,lag+dur-t)/.12,0,1)
        lateral=-side*3.2*np.sin((t-.35)*4) if f==3 and .35<t<1.92 else 0.
        lateral+=.65*np.sin(t*(2.5+seed%7*.2)+seed%13)
        desired=np.arctan2(d.qvel[1],max(3,d.qvel[0]))
        torque=2700*np.clip(14*(desired-d.qpos[2])-5*d.qvel[2],-1.6,1.6)
        d.qfrc_applied[:]=[-1500*a,1500*lateral,torque,-1500*b2*int(.3<t<1.3),0,0]
        mj.mj_forward(m,d)
        if k%20==0:
            times.append(round(d.time*1000))
            kin.append(d.sensordata[[0,1,5]].copy())
            cam.update_scene(d,camera='front')
            im=cam.render()
            imgs.append(cv2.imencode('.jpg',im[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,88])[1].tobytes())
        for j in range(d.ncon):
            c=d.contact[j]
            assert set(c.geom)=={m.geom('target').id,m.geom('ego').id}
            mj.mj_contactForce(m,d,j,force)
            if force[0]>0:
                if first<0:first=k
                impulse+=.005*force[0]
        if k<400:mj.mj_step(m,d)
    assert np.array_equal(times,CLOCK) and first!=0 and np.isfinite(kin).all()
    return np.asarray(kin),imgs,first,impulse

def generate(f):
    m=scene();d=mj.MjData(m)
    rows=[];frames=[];pointers=[0]
    with mj.Renderer(m,H,W) as cam:
        for g in manifest():
            if g['role']!='development' or g['family']!=f:continue
            for variant in g['variants']:
                x,images,when,impulse=episode(m,d,cam,f,g['seed'],variant)
                rows.append((x,when,impulse,g['seed']))
                for im in images:
                    frames.append(im);pointers.append(pointers[-1]+len(im))
    x,t,j,s=map(np.asarray,zip(*rows))
    np.savez(f'family{f}.npz',x=x,t=t,impulse=j,seed=s,clock=CLOCK,
        jpg=np.frombuffer(b''.join(frames),np.uint8),ptr=pointers)
    print(f,len(x),sum(t>=0),sum(t<0),flush=True)

if __name__=='__main__':
    path=Path('manifest.json')
    design=json.dumps(manifest(),sort_keys=True,separators=(',',':'))+'\n'
    if path.exists():assert path.read_text()==design
    path.write_text(design)
    print(hashlib.sha256(design.encode()).hexdigest(),flush=True)
    with ProcessPoolExecutor(3) as workers:list(workers.map(generate,range(5)))
