import torch, numpy as np, json
from transformers import Dinov2Model
from fetch import sha256,Path

def backbone():
    for name,value in [('config.json','1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d'),
                       ('model.safetensors','ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1')]:
        assert sha256(Path(name))==value
    return Dinov2Model.from_pretrained('.',local_files_only=True,use_safetensors=True).eval()

if __name__=='__main__':
    torch.set_num_threads(4)
    net=backbone()
    with torch.inference_mode():
        for b in range(8):
            pixels=np.load('pixels%d.npy'%b,mmap_mode='r').reshape(-1,3,224,224)
            features=[]
            for k in range(0,len(pixels),16):
                x=net(torch.tensor(pixels[k:k+16])).last_hidden_state
                features.append(torch.cat([x[:,0],x[:,1:].mean(1)],1).numpy())
            np.save('dino%d.npy'%b,np.vstack(features).reshape(-1,4,768))
            print('extracted',b,flush=True)
