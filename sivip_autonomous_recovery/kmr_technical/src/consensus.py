"""Post hoc robustness check. No label, timing interval or reference can enter the choice."""
import pandas as pd
from report import R
def decide(d):
    plus,minus=(d.loc[s] for s in [1,-1])
    return -1 if minus.converged and (not plus.converged or (
        minus.score+1e-12<plus.score and minus.objective<plus.objective)) else 1
def decisions():
    b=pd.read_csv(R/'branches.csv')
    rows=[]
    for (k,j),d in b.groupby(['key','layout']):
        assert d.converged.any()
        i=decide(d.set_index('init'))
        rows.append(dict(key=k,layout=j,init=i))
    return pd.DataFrame(rows)
if __name__=='__main__':decisions().to_csv(R/'consensus.csv',index=False)
