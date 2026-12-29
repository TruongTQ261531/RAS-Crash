"""One post-selection veto. No labels, reference channel, or trial metadata."""
import numpy as np

ANGLE_CAP = 2.0
KAPPA = np.sqrt(8) * np.tan(np.deg2rad(ANGLE_CAP))


def supported(x, tau, fs):
    """Use the eight rest-centered, 4 Hz filtered streams, after the rest."""
    if x.ndim!=3 or x.shape[1:]!=(8,3) or not np.isfinite(x).all():
        raise ValueError("eight finite triads required")
    mean=x.mean(axis=1)
    norm=np.linalg.norm(x-mean[:,None,:],axis=(1,2))
    count=int(np.count_nonzero(norm > tau+KAPPA*np.linalg.norm(mean,axis=1)))
    return count>=round(fs),count


def guarded(row,x,fs):
    keep,n=supported(x,row['tau'],fs)
    return {**row,'label':row['label'] if keep else -1,'supported_n':n,
            'status':row['status'] if keep else 'TRANSLATION_NOT_EXCLUDED'}
