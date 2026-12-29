"""KMR-Select with translation veto. Original kmr_select.py is the locked ablation."""
from kmr_select import run as ablation
from leakage import guarded


def run(rest,x,r,fs,group='lower',shock=None):
    rows=ablation(rest,x,r,fs,group,shock)
    rows['M1']=guarded(rows['M1'],x,fs)
    return rows
