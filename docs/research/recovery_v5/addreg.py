from register import *
with open('CANDIDATE_REGISTRY.csv','a') as f:
 w=csv.writer(f,lineterminator='\n')
 for row in [
  ('D7','Support loss from recorder movement','D6 tray','CPU','WreckWatch','recorder dynamics','N1.md','credible sensitivity'),
  ('M4','Local incremental rescue','D6 + D7','CPU','US20210256257A1','same alarm guarantee vs sensor union','recovery.md','A and P1–7'),
  ('M5','Local rescue persists under sensor adaptation','D6 mixed stress','CPU','Grace-BEV','same synchronized rescue vs augmented sensor','recovery.md','A on clean and equal stress')]:
    w.writerow([*row,'pending','pending','pending','pending','OPEN','see recovery','run follow-up'])
