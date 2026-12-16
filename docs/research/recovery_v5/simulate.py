"""Two contact solvers, inertial mount and software pinhole rendering."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import pymunk as pm, mujoco as mj, math, cv2, numpy as np,hashlib,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from split import rows
cv2.setNumThreads(1)
dt=.005
def engines(domain,mass,x0):
    if domain=='A':
        space=pm.Space()
        bodies=[]
        for m,u in zip(mass,x0):
            b=pm.Body(m,m*(4.4**2+1.8**2)/12)
            b.position=tuple(u[:2]);b.angle=u[2];b.velocity=tuple(u[3:5])
            sh=pm.Poly.create_box(b,(4.4,1.8))
            sh.elasticity=.12;sh.friction=.55
            space.add(b,sh);bodies.append(b)
        impulses=[]
        def contact(a,*_):impulses.append(a.total_impulse.length)
        space.on_collision(None,None,post_solve=contact)
        def advance(force):
            impulses.clear()
            for b,m,a in zip(bodies,mass,force):
                b.force=(m*a[0],m*a[1]);b.torque=b.moment*a[2]
            space.step(dt)
            return np.array([[*b.position,b.angle,*b.velocity,b.angular_velocity] for b in bodies]),sum(impulses)
    else:
        body=''.join(f'<body><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="hinge" axis="0 0 1"/><geom type="box" size="2.2 .9 .6" mass="{m}" friction=".3 .005 .001" solref=".028 1"/></body>' for m in mass)
        mod=mj.MjModel.from_xml_string('<mujoco><option gravity="0 0 0" timestep=".005"/><worldbody>'+body+'</worldbody></mujoco>')
        data=mj.MjData(mod)
        data.qpos[:]=x0[:,:3].flatten();data.qvel[:]=x0[:,3:].flatten()
        buf=np.empty(6)
        def advance(force):
            data.qfrc_applied[:]=[value for m,a in zip(mass,force) for value in (m*a[0],m*a[1],m*1.8833333333333333*a[2])]
            mj.mj_step(mod,data)
            impulse=0
            for j in range(data.ncon):
                mj.mj_contactForce(mod,data,j,buf);impulse+=max(0,buf[0])*dt
            return np.c_[data.qpos.reshape(2,3),data.qvel.reshape(2,3)],impulse
    return advance

def project(state,z,tilt,props):
    focal,height,lum,paint,offset=props
    x,y,angle=state[0,:3];a,b,theta=state[1,:3]
    c,s=math.cos(angle),math.sin(angle)
    horizon=31+focal*tilt
    pic=np.full((72,128),183,np.uint8);pic[max(0,int(horizon)):]=75
    def uv(X,Y,H):
        d=(X-x)*c+(Y-y)*s-.6
        if d<.15:return None
        return (int(64-focal*((Y-y)*c-(X-x)*s-offset)/d),int(horizon+focal*(height+z-H)/d))
    def poly(pts,value):
        if None not in pts:cv2.fillConvexPoly(pic,np.array(pts,np.int32),int(value))
    for side in [-1,1]:
        for lane in [1.85,5.5]:
            for j in range(int(x//6),int(x//6)+11):
                X=j*6
                poly([uv(X+p,side*lane+q,0) for p,q in [(0,0),(0,.13),(2,.13),(2,0)]],209)
        for j in range(int(x//8)+1,int(x//8)+9):
            X=j*8;Y=side*8
            poly([uv(X+p,Y,h) for p,h in [(0,0),(0,2+j%4),(4,2+j%4),(4,0)]],100+j%3*10)
    def car(dx,dy,h):return uv(a+dx*math.cos(theta)-dy*math.sin(theta),b+dy*math.cos(theta)+dx*math.sin(theta),h)
    for side in [-.9,.9]:
        poly([car(p,side,h) for p,h in [(-2.2,.2),(2.2,.2),(2.2,1.25),(-2.2,1.25)]],paint*.78)
    poly([car(-2.2,p,h) for p,h in [(-.9,.18),(.9,.18),(.9,1.46),(-.9,1.46)]],paint)
    for lo,hi,h1,h2,col in [(-.78,.78,1,1.4,39),(-.77,-.52,.63,.84,61),(.52,.77,.63,.84,61),(-.24,.24,.4,.58,223)]:
        poly([car(-2.2,p,h) for p,h in [(lo,h1),(hi,h1),(hi,h2),(lo,h2)]],col)
    return cv2.imencode('.jpg',cv2.convertScaleAbs(pic,alpha=lum),[cv2.IMWRITE_JPEG_QUALITY,88])[1].tobytes()

def trial(d,seed,family,change):
    r=np.random.default_rng(seed)
    B=d=='B'
    mass=r.uniform(1100 if not B else 1350,1850 if not B else 2050,2)
    v=r.uniform(15,22);closing=r.uniform(4,9)
    decel=r.uniform(4.6,8.2);delay=r.uniform(.26,.67);duration=r.uniform(.55,1.1)
    target_brake=r.uniform(2,4.5) if family==1 else 0
    sign=r.choice([-1,1]);off=sign*r.uniform(.05,1.2);side=0.
    if family==2:off=sign*r.uniform(2.3,3.4);side=-sign*r.uniform(1.0,2.35)
    if family==3:off=sign*r.uniform(1.1,2.1)
    # Kinematic planning approximation, actual contact is exclusively solver-derived.
    gap=max(3.4,closing*1.8-decel*(duration-.10)*(1.8-delay-duration/2)+target_brake*.95+r.uniform(-1,1))
    if family==3:off+=sign*.4*change;gap=max(1.4,gap-1.2)
    else:gap+=change
    state=np.array([[0.,0.,0.,v,0.,0.],[4.4+gap,off,math.atan2(side,v-closing),v-closing,side,0.]])
    step=engines(d,mass,state)
    props=(r.uniform(61,78) if not B else r.uniform(79,91),r.uniform(1.18,1.52),r.uniform(.82,1.15) if not B else r.uniform(.55,.9),r.uniform(64,194),r.uniform(-.32,.32))
    hump=r.random()<.5;start=r.uniform(4,21)
    w=2*math.pi*r.uniform(1.15,1.75);damp=r.uniform(.28,.45)
    mount=r.uniform(-.12,.12);phase=r.uniform(-math.pi,math.pi);height=r.uniform(.32,.68)
    z=zd=0.;first=-1;total=0.;images=[];a=[];force=[None,None];sway=r.uniform(.25,1.4)
    for k in range(401):
        t=k*dt
        if k%20==0:images.append(project(state,z,zd*.022,props))
        if k==400:break
        u=state[0]
        brake=decel*np.clip(min(t-delay,delay+duration-t)/.1,0,1)
        roll=sway*math.sin(t*4.3+phase)
        if family==3 and .4<t<1.75:roll+=sign*3.3*math.sin((t-.4)*4.65)
        for j,obj in enumerate(state):
            yaw=math.atan2(obj[4],max(1,obj[3]))
            torque=14*(yaw-obj[2])-5*obj[5]
            force[j]=(-brake if not j else -target_brake*float(.35<t<1.3),roll if not j else 0.,torque)
        state,imp=step(force)
        if imp>0:
            if first<0:first=k+1
            total+=imp
        # Vertical base excitation from the road, plus smooth profile irregularity.
        X=u[0];q=(X-start)/3.6576
        h=.002*math.sin(2.1*X+phase)
        if hump and 0<q<1:h+=.0381*(1-math.cos(2*math.pi*q))
        az=w*w*(h-z)-2*damp*w*zd;zd+=dt*az;z+=dt*zd
        ax,ay=(state[0,3:5]-u[3:5])/dt
        ang=u[2]+mount
        a.append([ax*math.cos(ang)+ay*math.sin(ang),ay*math.cos(ang)-ax*math.sin(ang),az,state[0,5]])
    # Independent fixed-bandwidth mount, 100 Hz cadence. Linear acceleration excludes gravity.
    a=np.array(a)
    from scipy.signal import butter,sosfilt
    filtered=sosfilt(butter(2,30,fs=200,output='sos'),a,axis=0)
    x=np.vstack([np.zeros(4),filtered[1::2]])
    x+=np.random.default_rng(seed*10+int((change+3)*2)).normal(size=x.shape)*[.11,.11,.16,.007]
    assert first!=1 and np.isfinite(x).all() and len(images)==21
    return x,images,first,total,hump

def batch(job):
    d,role=job
    data=[]
    for domain,part,seed,f in rows():
        if domain!=d or part!=role:continue
        for j,offset in enumerate([-2.2,-.65,.65,2.2]):
            data.append((*trial(d,seed,f,offset),seed,f,j))
    x,jpg,t,imp,hump,g,f,j=map(np.asarray,zip(*data))
    np.savez(role+d+'.npz',x=x,jpg=jpg,t=t,imp=imp,hump=hump,g=g,f=f,j=j)
    print(d,role,len(x),int(sum(t>0)),flush=True)
if __name__=='__main__':
    assert hashlib.sha256(Path('groups.csv').read_bytes()).hexdigest()=='727fb3933388f699db7add32440c2c2f5007ce2ef436d1c53979acee3aae8903'
    with ProcessPoolExecutor(4) as pool:list(pool.map(batch,[('A','TRAIN'),('A','CAL'),('A','DEVELOPMENT'),('B','DEVELOPMENT')]))
