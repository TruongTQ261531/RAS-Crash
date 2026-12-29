"""Build BibTeX from the local Crossref receipts. No network requests."""
import json,re,html,csv
from pathlib import Path
def tex(s):
    return html.unescape(s).replace('&',r'\&').replace('_',r'\_').replace('‐','-').replace('–','--').replace('’',"'")
def render():
    rows=json.load(open('upgrade/doi.json'))
    matrix=list(csv.DictReader(open('novelty.csv')))
    assert len(rows)==len(set(r['DOI'].lower() for r in matrix))==len(matrix)
    result=[]
    for row in matrix:
        k=row['key']
        v=rows[k]
        a=v['metadata']
        assert v['doi']==row['DOI'] and v['title']==row['title']
        kind='inproceedings' if a['type']=='proceedings-article' else 'article'
        fields={'author':' and '.join((u['family']+', '+u.get('given','')).strip().rstrip(',') for u in a['author']),
                'title':'{'+v['title']+'}',('booktitle' if kind=='inproceedings' else 'journal'):a['container-title'][0],
                'year':str(a['published']['date-parts'][0][0]),'volume':a.get('volume'),
                'pages':(a.get('page') or a.get('article-number') or '').replace('-','--'),'doi':v['doi']}
        result.append('@'+kind+'{'+k+', '+', '.join(n+'={'+tex(t)+'}' for n,t in fields.items() if t)+'}')
    return '\n'.join(result)+'\n'
if __name__=='__main__':Path('paper/sources.bib').write_text(render())
