from hypothesis import *
for k in ['C0','C1','R0','R1','CH0','CH5','RH0','RH3']:
 t,x,r,s=inputs(k)
 u,g=score_data(k)
 w=np.stack([np.interp(t,u,v) for v in g.T],1)
 D,c,p=match(x[(t>=13)&(t<19)],r,'lp')
 b=(t>=13)&(t<19)
 for hz in (4,):
    h=np.gradient(filt(w,hz),DT,axis=0)[b,2]
    a,n=[filt(fields(x,D[j],s)[0][:,2],hz)[b] for j in (0,17)]
    q=filt(w*w,hz)[b]
    X,Y=abs(r[0,:2])
    pred=-.5*h+.25*((Y/X)*(q[:,0]+q[:,2])+(X/Y)*(q[:,1]+q[:,2]))
    print(k,np.round([rms(h),rms(a-h),rms(n-h),np.corrcoef(pred,a-n)[0,1],1-rms(a-n-pred)/rms(a-n)],3),flush=True)
