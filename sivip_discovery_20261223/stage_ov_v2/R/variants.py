"""Generate an instrumented AB variant only from the pinned local source."""
from pathlib import Path
import solver_cand as frozen
from Q.evidence import duration
import numpy as np
from scipy.sparse.linalg import onenormest,splu,LinearOperator
def make(stable=True,init=False,trace=None):
 src=Path(frozen.__file__).read_text()
 src=src[src.index('def solve_kmrds_cand_1d'):]
 if init:src=src.replace('    w1 = np.ones(m1_n)','    x = y1_g.copy()\n    w1 = np.ones(m1_n)')
 if trace is not None:
  src=src.replace('x_prev = x.copy()', 'x_prev = x.copy(); b_prev=b.copy()')
  src=src.replace('        if it >= 5', '''        # Last fixed-weight subproblem diagnostics only
        trace[:] = [dict(rel=np.linalg.norm(x-x_prev)/(np.linalg.norm(x_prev)+1e-12),
                         db=np.linalg.norm(b-b_prev),objective=.5*sol@(A@sol)-rhs@sol,
                         normal_residual=max(abs(A@sol-rhs)),A=A)]
        if it >= 5''')
 env=dict(vars(frozen),trace=trace)
 if stable:env['filter_min_physical_duration']=duration
 exec(src,env)
 return env['solve_kmrds_cand_1d']
def cond(A):
 lu=splu(A)
 return onenormest(A)*onenormest(LinearOperator(A.shape,matvec=lu.solve,rmatvec=lambda x:lu.solve(x,'T')))
