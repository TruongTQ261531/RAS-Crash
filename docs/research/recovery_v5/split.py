import csv,hashlib
from pathlib import Path
def rows():
 for d in 'AB':
    for role,n,offset in [('TRAIN',240 if d=='A' else 0,0),('CAL',80 if d=='A' else 0,1000),('DEVELOPMENT',120,2000),('CONFIRMATION',5000,10000),('FINAL',5000,20000)]:
        for j in range(n):yield (d,role,100000*(1+(d=='B'))+offset+j,j%4)
if __name__=='__main__':
 s='domain,role,seed,family\n'+''.join(','.join(map(str,t))+'\n' for t in rows())
 Path('groups.csv').write_text(s);print(hashlib.sha256(s.encode()).hexdigest())
