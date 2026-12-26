"""Synthetic falsification probes only. No acquisition or performance replay."""
import os, sys, json, inspect, math
from pathlib import Path
import numpy as np
from audit import D, K, J, G, L, close

sys.path[:0] = list(map(str,(D,K,J,G)))
from kmrds import test_kmrds
from candidate_kmrds import test_candidate
from candidate_kmrds.solver_cand import filter_min_physical_duration as gate, KMRDSCandidateConfig
from kmrds.data_io import FROZEN_ACCEL_CFG as acc, FROZEN_GYRO_CFG as gyro
import run_phase6_practical_impact as phase6
import run_phase5_prospective_confirmation_v2 as evaluator

def leakage():
    g = np.arange(1000)*.005
    t = g[::2]
    def pipeline(shock):
        w = np.zeros((len(t),3))
        w[t>2.,2] = shock
        delta = phase6.compute_lever_arm_accel(g,t,w,np.array([.3,0,0]),lp_hz=10.)
        return phase6.strictly_causal_dual_imu_mcc_kf(g,g,g*0,t,-delta[::2,1],acc)
    leak = abs(pipeline(.03)-pipeline(0))[:401]
    def block(shift):
        y = np.where(g>.5,shift,0.)
        return phase6.fixed_lag_kmrds_cand(g,g,y,t,t*0,gyro)
    change = abs(block(.003)[0]-block(0)[0])
    assert max(leak)>1e-9 and change>1e-12
    return dict(resolution='B',synthetic_only=True,performance_recomputed=False,
                acceleration={'future_yaw_step_after_s':2.,'max_output_delta_through_2s':float(max(leak)),
                              'causal_invariance':'FAIL'},
                blocked={'primary_step_after_s':.5,'delta_at_time_zero':float(change),
                         'initial_block_horizon_s':.75,'500ms_invariance':'FAIL'},
                certification='withdrawn',emission_timing_measured=False)

def theory():
    k,nu,c=1.345,2.5,2.5
    cases=[]
    for a in [(acc.sig1_nom/(acc.sig2_nom*.55))**2,(gyro.sig1_nom/gyro.sig2_nom)**2]:
        for density in (1,.5):
            v=a*density/9
            h,t,m=k/v,math.sqrt(nu*(1/v-1)),c*math.sqrt(-2*math.log(v))
            close([k/h,nu/(nu+t*t),math.exp(-.5*(m/c)**2)],[v]*3)
            cases.append(dict(alpha=a,density=density,huber=h,student=t,mcc=m))
    alpha=.25
    def hub(z):
        return 1 if z<=k else k/z
    def student(z):
        return nu/(nu+z*z)
    def step(w,x,u):
        return u*w(u-x)/(w(u-x)+alpha*w(.5*x))
    for x in (0,1,4):
        close(step(hub,x,1e12),k/(alpha*hub(.5*x)))
    assert step(hub,.95,1)<.95 and step(student,1,100)<1
    # Uniform-grid examples and a machine precision boundary probe.
    def mask(t,n):
        return bool(gate(t,np.arange(len(t))<n,.015)[0])
    t=np.arange(20)/100
    assert not mask(t,1) and mask(t,2)
    assert not mask(t/2,2) and mask(t/2,3)
    counts=[sum(mask(np.arange(20)/200 + i*.005 + offset,3) for i in range(100))
            for offset in (0.,1.7e9)]
    return dict(thresholds=cases,student_T1_u100=step(student,1,100),
                huber_limits_at_x_0_1_4=[step(hub,x,1e12) for x in (0,1,4)],
                three_sample_200Hz_accepted_of_100_by_origin_0_and_1700000000=counts)

def run(out):
    assert __debug__
    tests=[]
    for mod,n in [(test_kmrds,8),(test_candidate,3)]:
        suite=[(name,fn) for name,fn in inspect.getmembers(mod,inspect.isfunction) if name.startswith('test_')]
        assert len(suite)==n
        for name,fn in suite:
            fn()
            tests.append(name)
    p=json.loads((K/'FROZEN_CONFIRMATION_PROTOCOL.json').read_text())['candidate_under_test']
    for cfg,key in [(acc,'frozen_accel_cfg'),(gyro,'frozen_gyro_cfg')]:
        cand=KMRDSCandidateConfig(**vars(cfg))
        assert all(getattr(cand,k)==v for k,v in p[key].items())
    for name,obj in [('CAUSALITY_TEST_RECEIPT',leakage()),('THEORY_NUMERICAL_CHECK',theory()),('UNIT_TESTS',tests)]:
        (out/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
if __name__=='__main__':
    run(L)
