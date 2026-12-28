import json,csv
from pathlib import Path
d=Path('/workspace/scratch/lit')
out=open('paper/sources.bib','w')
rows=[]
def put(key,paper,seen,difference):
    v=paper['biblio']
    authors=' and '.join(a['author']['display_name'] for a in paper['authorships'])
    title=paper['title']
    j=paper['primary_location']['source']['display_name']
    doi=paper['doi'].split('doi.org/')[1]
    if key=='smimu':doi='10.1109/TIM.2026.3676210'
    pages=v['first_page']+('--'+v['last_page'] if v['last_page'] and v['last_page']!=v['first_page'] else '')
    line=f'@article{{{key},author={{{authors}}}, title={{{{{title}}}}}, journal={{{j}}},year={{{paper["publication_year"]}}},volume={{{v["volume"]}}},pages={{{pages}}},doi={{{doi}}}}}'
    print(line.replace('‐','-'),file=out)
    rows.append((key,title,doi,seen,difference))
data=[
('mag','mag',None,'PMC full paper Fig 7 and Table 2','Layout source, no claim about actual software or a hardware fault'),
('smimu','citing',1,'Author version arXiv:2510.08161','Diagonal pairs match our drawing interpretation. We test a fixed relative mapping and face-specific transfer, not their attitude performance.'),
('skog','oa0',0,'Author version arXiv:1509.06494','Position-conditioned concentrated likelihood and sign ambiguity. We test motion suppression under discrete label error.'),
('naa','oa1',0,'Author version arXiv:2108.09834','Array geometry and correlated errors in temporal estimation. We isolate cross-face convention before integration.'),
('schopp','cal',None,'OpenAlex indexed abstract','Reference-free pose and motion estimation predates this work. Discrete falsification on fixed arrays is narrower.'),
('unc','alex0.json',6,'OpenAlex indexed abstract/metadata','Continuous geometry uncertainty. Our hypothesis is a discrete cyclic correspondence.'),
('unlab','oa4',0,'OpenAlex indexed abstract','Permutation in random linear systems. Our constrained cuboid has a gauge symmetry.'),
('tan','oa6',0,'OpenAlex indexed abstract','Observability by sensor configuration, not a sufficiency claim from rank alone.'),
('field','oa6',1,'OpenAlex metadata','Acceleration field reconstruction as related problem, no priority claimed for affine estimation.'),
('lu','citing',8,'Crossref abstract','Noncentered accelerometers and orthogonality constraints, not a tested comparison here.')]
for key,name,i,scope,gap in data:
    j=json.load(open(d/name))
    put(key,j if i is None else j['results'][i],scope,gap)
for key,name,i,scope,gap in [('carl','ref2',0,'Crossref metadata','General self-calibration, no priority claim'),('chang','adc9cf',None,'Crossref abstract','12-state navigation model, not the present channel test')]:
    src=json.load(open(d/name if i is not None else d.parent/'stmeta'/name))['message']
    a=src if i is None else src['items'][i]
    put(key,dict(biblio=dict(first_page=a.get('page') or a.get('article-number') or '',last_page=None,volume=a['volume']),authorships=[dict(author=dict(display_name=b['given']+' '+b['family'])) for b in a['author']],title=a['title'][0],publication_year=a['published']['date-parts'][0][0],primary_location=dict(source=dict(display_name=a['container-title'][0])),doi='https://doi.org/'+a['DOI']),scope,gap)
with open('novelty.csv','w') as f:
 w=csv.writer(f);w.writerow(['key','title','DOI','evidence_level','overlap_and_boundary']);w.writerows(rows)
