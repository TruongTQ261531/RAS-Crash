import csv, json, hashlib
from pathlib import Path
from collections import Counter

def count(path):
    rows = [r for r in csv.DictReader(open(path)) if r['method']=='B3' and r['group']=='lower' and not r['key'].startswith('MM')]
    unique={(r['key'], int(r['truth'])) for r in rows}
    assert len(rows)==len(unique)==432 and len({k for k,t in unique})==18
    assert all(0<=t<24 for k,t in unique)
    right=sum(r['truth']==r['label'] for r in rows)
    abstain=Counter(r['key'] for r in rows if r['label']=='-1')
    assert right==360 and abstain=={'CB1':24,'RB1':24,'RH4':24}
    print(path, right, len(rows),abstain)
    return right
assert count('direct.csv')==count('stress.csv')
assert '360/432' in Path('../kmr_core/paper/injections.tex').read_text()
assert 'constant spin about $x$' in Path('../kmr_core/paper/article.tex').read_text()
assert 'constant spin about $x$' in Path('paper/article.tex').read_text()
for m in json.load(open('doi_audit.json')):
    bib=Path('paper/sources.bib').read_text()
    assert m['DOI'] in bib and m['title'][0] in bib
    print(m['DOI'],m['title'][0],m['published'])
