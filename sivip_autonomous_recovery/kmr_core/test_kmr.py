import numpy as np
from kmr_select import P,geometry,distance,operators,run
def cross(v):
    return np.cross(v,np.eye(3)).T
def test_duality():
    rng=np.random.default_rng(891)
    B=np.sign(geometry(1)[:4,:2])
    maximum=0
    for ratio in [.5,.75,1,1.5,2]:
        A=B*[ratio,1]
        for j,p in enumerate(P):
            w=rng.normal(size=3)
            h=.7
            S=np.outer(w,w)-w@w*np.eye(3)
            H=(S+cross([0,0,h]))[:2,:2]
            G=np.linalg.lstsq(A,A[p]@H.T,rcond=None)[0].T
            a,b,c,d=(B[p].T@B/4).ravel()
            expected=a*S[0,0]+d*S[1,1]+(ratio*b+c/ratio)*S[0,1]+(ratio*b-c/ratio)*h
            maximum=max(maximum,abs(expected-np.trace(G)))
            if j==17:
                assert abs(G[0,0]-(h-w[0]*w[1])/ratio)<1e-12
                assert abs(G[1,1]-(h+w[0]*w[1])*ratio)<1e-12
    print('trace maximum',maximum)
    assert maximum<1e-12
def test_pure_yaw_unique():
    for ratio in [.5,1,2]:
        A=np.sign(geometry(1)[:4,:2])*[ratio,1]
        for pair in [[(-1,0),(1,0)],[(-.1,2),(.8,1)],[(-1,0),(1,0),(0,1)]]:
            keep=[]
            for j,p in enumerate(P):
                for h,w in pair:
                    H=np.array([[-w*w,-h],[h,-w*w]])
                    Y=A[p]@H.T
                    G=np.linalg.lstsq(A,Y,rcond=None)[0]
                    if np.linalg.norm(A@G-Y)>1e-12 or np.linalg.eigvalsh(G+G.T)[1]>1e-12:break
                else:keep.append(j)
            assert keep==([0] if any(w!=0 for _,w in pair) else [0,7])
def test_exceptions():
    S=np.diag([0.,-1])
    assert np.linalg.eigvalsh(S@np.diag([-1,1])).max()==0
    for sign in (-1,1):
        # With nonplanar rate, a sign change alone need not give a trace violation.
        w=np.array([1.,-1.,0.])
        H=(np.outer(w,w)-np.eye(3)*2+cross([0,0,.1*sign]))[:2,:2]
        assert np.trace(H@np.array([[0,2],[-.5,0]]))<0
def test_projections():
    rng=np.random.default_rng(85)
    for n in [2,3]:
        for _ in range(70):
            a=rng.normal(size=(n,n));a=(a+a.T)/2
            l,V=np.linalg.eigh(a)
            if n==3:
                mu=max(0,-np.mean(l[:2]))
                target=mu*(np.outer(V[:,-1],V[:,-1])-np.eye(3))
            else:target=V@np.diag(np.minimum(l,0))@V.T
            assert abs(distance(a)-np.sum((target-a)**2))<1e-12
def test_quiet():
    rest=np.zeros((80,8,3))
    a=np.broadcast_to(np.arange(160.)[:,None,None],(160,8,3))
    z=run(rest,a,geometry(2),40)
    assert z['B3']['label']==z['M1']['label']==-1
def test_joint():
    r=geometry(3)
    _,Q,_=operators(r,'joint')
    assert np.max(abs(Q-Q[:1]))<1e-12
