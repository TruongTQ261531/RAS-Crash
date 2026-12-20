"""JPEG fixtures exercise accounting only. No fixture provides Q5 evidence."""
import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from scripts import bench_real_jpeg_q5 as bench


class Engine:
    source = "unit fixture"
    router = SimpleNamespace(cut=(.2,5.),ood=.5)

    def __init__(self):
        self.calls=[]

    def preprocess(self,frames):
        self.calls.append(("prep",len(frames)))
        return frames

    def forward(self,batch):
        self.calls.append(("net",len(batch)))
        return batch

    def visual_quality(self,batch):
        self.calls.append(("pca",len(batch)))
        return .4 if batch[0].mean()<100 else .5


def fixture_files(tmp_path,k):
    for j,value in enumerate((0,80,140)):
        ok,buf=cv2.imencode(".jpg",np.full((24,32,3),value,np.uint8))
        assert ok
        for i in range(k):
            (tmp_path/f"{j}-{i}.jpg").write_bytes(buf.tobytes())
    return bench.camera_files(tmp_path)


@pytest.mark.parametrize("k",[2,4])
def test_control_paths_no_image_work(k,monkeypatch):
    def forbidden(*args):
        pytest.fail("Unexpected JPEG access")
    monkeypatch.setattr(Path,"read_bytes",forbidden)
    monkeypatch.setattr(cv2,"imdecode",forbidden)
    for trigger,dropout,key in [(False,False,bench.SKIP),(True,True,bench.LOST)]:
        branch,t=bench.measure([Path("absent.jpg")]*k,None,trigger,dropout)
        assert branch==key and all(t[s]==0 for s in bench.STAGES[:-1])


@pytest.mark.parametrize("k",[2,4])
def test_camera_work(k,tmp_path,monkeypatch):
    files=fixture_files(tmp_path,k)
    calls=[]
    decode=cv2.imdecode
    def spy(*args):
        calls.append("decode")
        return decode(*args)
    monkeypatch.setattr(cv2,"imdecode",spy)
    engine=Engine()
    for j,expected in enumerate((bench.DARK,bench.OOD,bench.FUSED)):
        engine.calls.clear()
        key,t=bench.measure(files[j*k:(j+1)*k],engine)
        assert key==expected and len(calls)==(j+1)*k
        assert engine.calls==([] if not j else [("prep",k),("net",k),("pca",k)])
        assert t["total"]>=sum(t[s] for s in bench.STAGES[:-1])
        assert all(t[s]>0 for s in bench.STAGES[:4])
        assert all((t[s]>0)==bool(j) for s in ("preprocess","mobilenet","pca_qv"))


@pytest.mark.parametrize("k",[2,4])
def test_warmup_exclusion_and_missing_branches(k,tmp_path):
    files=fixture_files(tmp_path,k)
    engine=Engine()
    result=bench.benchmark(files,k,engine,2,5)
    assert result["events"]==3 and len(engine.calls)==2*(1+2+5)*3
    assert len(result["groups"])==5
    for row in result["groups"]:
        assert (row["K"],row["runs"],row["warmup"])==(k,5,2)
        for p in row["statistics_ms"].values():
            assert 0<=p["p50"]<=p["p95"]<=p["p99"]
    row=bench.benchmark(files[:k],k,engine,1,1)["groups"][-1]
    assert row["runs"]==0 and row["statistics_ms"]=="N/A"


def test_wait(tmp_path,capsys):
    for args in ([],["--jpeg-dir",str(tmp_path)]):
        bench.main(args)
        assert json.loads(capsys.readouterr().out)["status"]==bench.WAIT
    with pytest.raises(ValueError):
        bench.decode(b"not jpeg")
