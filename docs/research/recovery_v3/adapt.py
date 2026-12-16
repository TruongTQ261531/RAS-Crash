"""Recovery after fold selection instability. Preserve paired event assignments."""
import numpy as np
from learn import arrays,splits,cnn,clean
import torch
from torch import nn

def temporal(x,y,t,v,seed):
    # Shared per-keyframe projection plus learned attention, no frame times.
    torch.manual_seed(seed)
    a=torch.tensor(np.clip((x-x[t].mean((0,1)))/(x[t].std((0,1))+1e-4),-5,5),dtype=torch.float32)
    b=torch.tensor(y,dtype=torch.float32)
    class Head(nn.Module):
        def __init__(self):
            super().__init__()
            self.map=nn.Sequential(nn.Dropout(.35),nn.Linear(x.shape[-1],32),nn.GELU())
            self.attn=nn.Linear(32,1)
            self.out=nn.Sequential(nn.Dropout(.3),nn.Linear(64,1))
        def forward(self,u):
            z=self.map(u)
            w=self.attn(z).softmax(1)
            return self.out(torch.cat([(w*z).sum(1),z[:,3]-z[:,0]],1)).flatten()
    model=Head()
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.05)
    loss=nn.BCEWithLogitsLoss(pos_weight=torch.tensor(2.))
    for _ in range(6):
        for i in torch.as_tensor(t)[torch.randperm(len(t))].split(64):
            opt.zero_grad()
            loss(model(a[i]),b[i]).backward()
            opt.step()
    model.eval()
    with torch.no_grad():return model(a[v]).sigmoid().numpy()

if __name__=='__main__':
    torch.set_num_threads(1)
    d,ix=arrays(96);y=d['y']
    x=clean(d['val'])
    z=np.concatenate([np.load('dino%d.npy'%b) for b in range(8)])[ix]
    for f,tr,te,inner in splits(d):
        scores={'C0':np.load(f'sensor96_{f}.npz')['CNN']}
        for t,v in inner+[(tr,te)]:
            for j in range(3):
                if j:scores.setdefault(f'C{j}',np.full(len(y),np.nan))[v]=cnn(x,y,t,v,1567+j)
                for key,u in [('M',d['z'][:,:4]),('D',z)]:
                    scores.setdefault(key+str(j),np.full(len(y),np.nan))[v]=temporal(u,y,t,v,1567+j)
        np.savez(f'adapt{f}.npz',**scores)
        print('adapt',f,flush=True)
