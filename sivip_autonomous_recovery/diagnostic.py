from io_mag import *
from spatial import *
from scipy.signal import butter,sosfiltfilt
def low(z,f=2):return sosfiltfilt(butter(4,f,fs=1/.008333,output='sos'),z,axis=0)
def rms(x):return np.mean(x*x,axis=0)**.5
def inspect(key):
    t,x,r,s=inputs(key)
    u,g=score_data(key)
    w=interp1d(u,g,axis=0,fill_value='extrapolate')(t)
    ix=(t>=26)&(t<t[-1]-2)
    y,R,res=fields(x,r,s)
    H=(np.linalg.pinv(design(r))@x)[:,1:].transpose(0,2,1)
    print(key,'RMS w',rms(w[ix]),'speed range',np.percentile(w[ix,2],[0,50,100]),'mean base accel',rms(x[ix].mean(1)))
    print('cross max',np.max(abs(np.corrcoef(y[s].T)[:3,3:])), 'nonrigid',rms(res[ix].ravel()))
    for f in [1,5,25]:
        a=np.gradient(low(w,f),.008333,axis=0)[ix]
        z=low(y,f)[ix]
        h=low(H,f)[ix]
        print('f',f,'alpha',rms(a),'est',rms(z[:,:3]),'corr',np.corrcoef(a.T,z[:,:3].T)[:3,3:].diagonal())
        print('corr wz derived alpha',np.corrcoef(np.array([a[:,2],h[:,1,0],-h[:,0,1],z[:,2]]))[0])
        print('corr wz2',np.corrcoef(np.array([w[ix,2]**2,-h[:,0,0],-h[:,1,1],-h[:,2,2]]))[0])
    print('late offset',y[-700:].mean(0))
if __name__=='__main__':
    np.set_printoptions(precision=3,suppress=True)
    for k in ['C0','R0','C1','R1']:inspect(k)
