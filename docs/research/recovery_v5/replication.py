"""Compare the restart to the two committed Intel development tables."""
import csv,json,hashlib,platform
from pathlib import Path
def table(p):
    with open(p) as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    ref=table('MODEL_RESULTS.csv')
    new=table('details.csv')+table('tray/details.csv')
    key=lambda l:tuple(l[k] for k in ['panel','model','rule','subset'])
    assert list(map(key,ref))==list(map(key,new))
    def diff(metric):
        return max(abs(float(a[metric])-float(b[metric])) for a,b in zip(ref,new) if a[metric])
    r=dict(reference='4ec9fad0732f3f552c83cab7c58ddd5b7d354907',
           python=platform.python_version(),model=digest('model.b64'),dev=digest('dev.npz'),provenance=digest('DATA_PROVENANCE.json'),
           rows=len(ref),max_delta={k:diff(k) for k in ['tp','fp','ap','auc','brier','ece']},
           changed_counts=[key(a) for a,b in zip(ref,new) if a['tp']!=b['tp'] or a['fp']!=b['fp']])
    print(r)
    Path('replication.json').write_text(json.dumps(r,indent=1)+'\n')
if __name__=='__main__':main()
