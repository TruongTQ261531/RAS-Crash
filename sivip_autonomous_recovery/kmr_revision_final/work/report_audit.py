"""Check DOI numbering in the built bibliography and actual display labels."""
import re
from pathlib import Path

keys=re.findall(r'^\\bibitem.*\]\{([^{}]+)\}',Path('paper/article.bbl').read_text(),re.M)
assert len(keys)==27 and keys[6]=='lu' and keys[11]=='smimu'
text=Path('paper/byrecord.tex').read_text().splitlines()
assert [a.split(' ')[0] for a in text[:4]]==['D1','D2','D3','D4']
assert len(text)==36
print('PASS 27 citations, DOI keys at 7 and 12, D1-D4')
