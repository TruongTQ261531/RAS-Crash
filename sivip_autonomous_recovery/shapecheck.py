from diagnostic import *
for key in ['C0','C1','R0','R1']:
    t,x,r,s=inputs(key)
    u,g=score_data(key)
    w=interp1d(u,g,axis=0,fill_value='extrapolate')(t)
    ix=(t>=26)&(t<t[-1]-2)
    a=np.gradient(low(w,4),.008333,axis=0)
    h=low(x-x.mean(1,keepdims=True),4)
    b=np.linalg.lstsq(np.c_[a,low(C(w),4),low(x.mean(1),4),np.ones(len(a))][ix],h[ix].reshape(ix.sum(),24),rcond=None)[0].reshape(-1,8,3)
    print(key,'nominal vs effective xy pairs inferred by regression FOR DIAGNOSIS ONLY')
    print(np.round(np.c_[IDs,r,b[2,:,1],-b[2,:,0],-b[1,:,2],b[0,:,2],b[1,:,0],-b[0,:,1]],3))
