import numpy as np
def anchored(a,noise,designs):
    """Fit lower locations from centered upper samples, refit anchors for every joint rotation.
    Spectral subspace Procrustes matches the three leading Gram vectors to the design span.
    """
    z=a.transpose(1,0,2).reshape(8,-1)
    gram=z@z.T/z.shape[1]
    v=noise.transpose(1,0,2).reshape(8,-1)
    _,u=np.linalg.eigh(gram-v@v.T/v.shape[1])
    basis=designs/np.linalg.norm(designs,axis=1,keepdims=True)
    s=np.linalg.svd(basis.transpose(0,2,1)@u[:,-3:],compute_uv=False)
    spec=np.maximum(0,6-2*s.sum(1))
    # LS via 2x2 sufficient statistics. Center lower slots separately.
    op=np.linalg.pinv(designs[:,4:,:2])
    cross=gram[:4,4:]-gram[:4,4:].mean(0)
    loc=cross@op.transpose(0,2,1)@np.linalg.pinv(op@gram[4:,4:]@op.transpose(0,2,1),rcond=1e-12)
    return ((loc-designs[:,:4,:2])**2).sum((1,2)),spec
