import hashlib
import json

import numpy as np
import pytest

from acquisition import screen
from kmr_select import geometry


def test_sealed_static(tmp_path):
    f = tmp_path/'rig.npz'
    data = dict(t=np.arange(200)/100, r=geometry(1),
                rest=np.zeros((800,8,3)), motion=np.zeros((200,8,3)))
    np.savez(f, **data)
    digest = lambda: hashlib.sha256(f.read_bytes()).hexdigest()
    result = screen(f, digest(), 100.)
    json.dumps(result, allow_nan=False)
    for row in result['decisions'].values():
        assert row['label'] == -1 and 'slots' not in row and 'top' not in row
    with pytest.raises(ValueError, match='unverified'):
        screen(f, '0'*64, 100.)
    np.savez(f, **data, gyro=np.zeros(10))
    with pytest.raises(ValueError, match='only'):
        screen(f, digest(), 100.)
    data['t'][0] = -1
    np.savez(f, **data)
    with pytest.raises(ValueError, match='irregular'):
        screen(f, digest(), 100.)
