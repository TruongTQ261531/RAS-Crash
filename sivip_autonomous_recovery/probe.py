from diagnostic import *
from pairing import *
for key in ['C0','C1','R0','R1']:
    t,x,r,s=inputs(key)
    u,g=score_data(key)
    w=interp1d(u,g,axis=0,fill_value='extrapolate')(t)
    ix=(t>=26)&(t<t[-1]-2)
    for mode in ['raw','lp']:
        for m in [s,(t>=13)&(t<19),t>=24,ix&(t<t[-1]/2),ix&(t>=t[-1]/2)]:
            D,c,p=match(x[m],r,mode)
            print(key,mode,round(t[m][0],1),perms[c.argmin()],perms[p.argmin()],*(round(v,3) for v in [c.min()/c[0],np.sort(c)[1]/c.min(),p.min()/p[0],np.sort(p)[1]/p.min()]))
    for j in [0,np.where((perms==[2,3,1,0]).all(1))[0][0]]:
        y,R,res=fields(x,D[j],s)
        a=np.gradient(low(w,4),.008333,axis=0)[ix]
        print('alpha calibrated',key,j,'rms error',rms(a-low(y,4)[ix,:3]),'yaw corr',np.corrcoef(a[:,2],low(y,4)[ix,2])[0,1],'C rms error',rms(low(y,4)[ix,3:]-C(w[ix])))
