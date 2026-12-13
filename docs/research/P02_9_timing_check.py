"""P02.9 theoretical timing audit, no dataset payload, no model.
Run with Python NumPy/SciPy; source grid from P01.4-R metadata.
"""
import math
import numpy as np
from scipy.signal import firwin, freqz
import scipy
print("SciPy", scipy.__version__)
print("rate,k,taps,atten_at_target_nyquist_db,min_post,max_post,empty_phases,first_available_min_ms,first_available_max_ms")
for rate in (25,50,100,200,400,500,1000):
    q=2000//rate
    for k in (2,4,8):
        n=k*q+1
        h=firwin(n,.75/q,window="hamming")
        _,resp=freqz(h,worN=[np.pi/q])
        attenuation=-20*np.log10(max(abs(resp[0]),1e-15))
        outputs=[[i for i in range(phase,151,q) if i>=50 and i>=n-1] for phase in range(q)]
        delays=[(a[0]-50)*.5 for a in outputs if a]
        print(rate,k,n,round(attenuation,2),min(map(len,outputs)),max(map(len,outputs)),sum(not a for a in outputs),min(delays) if delays else "NA",max(delays) if delays else "NA",sep=",")
print("zero-event one-sided 95% upper bounds under independent Bernoulli trials only")
for n in (10,20,30,106,299):
    print(n,1-math.pow(.05,1/n))
