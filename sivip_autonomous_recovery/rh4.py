from replication import *
k='RH4'
t,x,r,s=inputs(k)
u,g=score_data(k)
y=signals(t,x,r,s)[3]
out,_=compare(t,r,y,u,g,4,0,'technical_diagnostic')
print(out)
