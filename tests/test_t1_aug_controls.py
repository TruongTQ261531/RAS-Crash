"""Public contract tests for T1. No private inputs or checkpoint deserialization."""
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
import pytest
from sklearn.metrics import average_precision_score

from scripts import run_t1_aug_controls as t


def test_denied_keys_never_reach_archive():
    source = Mock()
    archive = t.Development(source)
    for key in ("0_test","4_test","0_test.npy","test","0_train.npy","5_train"):
        with pytest.raises(PermissionError):
            archive[key]
    assert archive.access == []
    assert not source.mock_calls
    archive = t.Development({"0_train":[3]})
    assert archive["0_train"]==[3]


def test_hash_barrier_precedes_unpickle(tmp_path, monkeypatch):
    blob = tmp_path/"models.pkl"
    blob.write_bytes(b"fake")
    manifest = tmp_path/"phase1_manifest.sha256"
    manifest.write_text(f"{t.digest(blob)}  models.pkl\n")
    pin = t.digest(manifest)
    assert t.manifest(manifest,pin)["models.pkl"] == t.digest(blob)
    blob.write_bytes(b"changed")
    with pytest.raises(ValueError,match="Hash mismatch"):
        t.manifest(manifest,pin)
    with pytest.raises(ValueError,match="Manifest mismatch"):
        t.manifest(manifest,"0"*64)
    monkeypatch.setattr(t.pf,"ZIP",blob)
    monkeypatch.setattr(t.pf,"SPLIT",blob)
    monkeypatch.setattr(t.pf,"ZIP_SHA",t.digest(blob))
    monkeypatch.setattr(t.pf,"SPLIT_SHA",t.digest(blob))
    monkeypatch.setattr(t,"PINS",{tmp_path/"phase1_manifest.sha256":"a",tmp_path/"evidence.sha256":"b"})
    with patch.object(type(blob),"stat",return_value=SimpleNamespace(st_size=115437356)), \
            patch.object(t.pickle,"loads") as unpickle:
        for failures in ([ValueError("private")],[{},ValueError("public")]):
            with patch.object(t,"manifest",side_effect=failures) as verify:
                with pytest.raises(ValueError):
                    t.load_locks()
                assert verify.call_count==len(failures)
                unpickle.assert_not_called()


def test_exact_control_inputs_and_clean_temperature():
    x = np.random.default_rng(1).normal(size=(12,80,8))
    y = np.arange(12)%2
    tr,tu = np.array([0,3,2,7,4]),np.arange(8,12)
    vision = {}
    for j,key in enumerate(t.data.VARIANTS):
        vision[key]=np.full((12,4,4),j)
        vision[key+"_quality"]=np.ones((12,4,3))
    plan,batches = t.v.augment(x,vision,tr,t.B,2)
    expected = {k:dict(count=len(ids),order_sha256=sha256(ids.tobytes()).hexdigest())
                for k,ids in plan.items()}
    full=t.v22.mixed(batches)
    labels=y[np.concatenate(list(plan.values()))]
    pilot=Mock()
    pilot.scale.side_effect=lambda a:a+1
    pilot.tabular.transform.side_effect=lambda a:a*2
    pilot.camera.transform.side_effect=lambda f,drop:(f[:,0],None)
    m,h,b=Mock(),Mock(),Mock()
    for mock in (m,h,b):
        mock.fit.return_value=mock
    m.decision_function.return_value=np.arange(4.)
    h.decision_function.return_value=np.arange(4.)+10
    with patch.object(t.v,"augment",wraps=t.v.augment) as aug, \
            patch.object(t.im,"histgb",side_effect=[m,h]) as hist, \
            patch.object(t,"HistGradientBoostingClassifier",return_value=b) as tree, \
            patch.object(t.v22,"temperature",side_effect=[2.,3.]) as temp:
        ma,ba,half=t.train_controls(pilot,x,y,vision,tr,tu,t.B,2,expected)
    aug.assert_called_once_with(x,vision,tr,t.B,2)
    assert [c.args for c in hist.call_args_list]==[(44,),(44,)]
    tree.assert_called_once_with(random_state=44)
    for i,(model,n) in enumerate(((m,3*len(tr)),(h,2*len(tr)))):
        X,Y=model.fit.call_args.args
        np.testing.assert_equal(X,full.x[:n]+1)
        np.testing.assert_equal(Y,labels[:n])
        np.testing.assert_equal(model.decision_function.call_args.args[0],x[tu]+1)
        np.testing.assert_equal(temp.call_args_list[i].args[0],model.decision_function.return_value)
        np.testing.assert_equal(temp.call_args_list[i].args[1],y[tu])
    np.testing.assert_allclose(ma.predict(pilot,x[tu]),t.v22.prob(np.arange(4.),2.))
    pilot.tabular.transform.assert_called_once()
    pilot.camera.transform.assert_called_once()
    X,Y=ba.fit.call_args.args
    np.testing.assert_allclose(X,np.column_stack([2*t.im.statistics(full.x+1),full.frames[:,0]]))
    np.testing.assert_equal(Y,labels)
    assert ma.temp==2 and half.temp==3


def test_calibration_grid_and_over_budget_rejection():
    y=np.arange(240)%2
    p=np.linspace(.01,.99,len(y))
    out={k:(p,None) for k in (*t.MAIN,t.HALF)}
    s=np.arange(len(y))%3
    for k in t.v.ROUTED:
        out[k]=(p,s)
    expected=t.ev.calibrate(y,p)
    locked={k:{str(a):t.ev.routed_threshold(y,p,s,expected[a],a) if k in t.v.ROUTED
               else expected[a] for a in t.ev.ALPHAS} for k in t.LOCKED}
    with patch.object(t.ev,"calibrate",wraps=t.ev.calibrate) as cal:
        limits,checks=t.calibrate(y,out,locked)
    assert cal.call_count==6
    assert limits[t.MA]==limits[t.BA]==expected
    assert len(checks)==30 and all(r["fp"]<=r["budget"] and not r["over_budget"] for r in checks)
    with patch.object(t.ev,"alarms",return_value=np.ones(len(y),bool)):
        with pytest.raises(ValueError,match="Over FP budget"):
            t.calibrate(y,out,locked)
    locked[t.v.M1]["0.02"]=-1
    with pytest.raises(ValueError,match="Locked threshold mismatch"):
        t.calibrate(y,out,locked)


def test_identical_cluster_draws_and_ties():
    y=np.arange(100)%2
    groups=np.arange(100)//4
    w,rejected=t.cluster_weights(groups,3,y)
    assert w.shape==(1001,100) and not w.flags.writeable
    np.testing.assert_equal(w[:,::4],w[:,3::4])
    np.testing.assert_equal(w,t.cluster_weights(groups,3,y)[0])
    p=np.repeat(np.arange(10)/10,10)
    models=(t.v.M1,t.MA,t.BA)
    cut={k:t.ev.calibrate(y,p) for k in models}
    with patch.object(t.ev,"bootstrap_metrics",wraps=t.ev.bootstrap_metrics) as bootstrap:
        m=t.metrics(y,{k:(p,None) for k in models},{proto:cut for proto in t.v.PROTOCOLS},w)
        assert len(bootstrap.call_args_list)==3 and all(c.args[3] is w for c in bootstrap.call_args_list)
    np.testing.assert_equal(m[t.MA],m[t.BA])
    for i in (0,1,19):
        ids=np.repeat(np.arange(len(y)),w[i])
        assert m[t.MA][i,0,2]==pytest.approx(average_precision_score(y[ids],p[ids]),abs=1e-12,rel=0)
    assert t.intervals(m[t.BA][:,0]-m[t.MA][:,0])["recall_high"]==0


def test_branch_uses_only_primary_candidate_and_correct_protocol():
    common=dict(mode=t.B,alpha=.02,scenario_protocol=True,delta_recall_low=.01,
                delta_ap_low=0.,delta_fpr=.0025,candidate_fpr=.025)
    pairs=[dict(common,scenario=s,candidate=c,reference=k)
           for s,c,k in t.product((t.DEG,"clean","blur"),t.CANDIDATES,t.REFERENCES)]
    videos=[dict(common,scenario=s,model=k,how=h,seed="mean")
            for s,k,h in t.product(("clean",t.DEG),t.SHUFFLED,("global","within_class"))]
    tables=dict(t1_paired_ci_tune=pairs,t1_video_shuffle_tune=videos)
    pairs[0]["delta_recall_low"]=0
    pairs[1]["candidate_fpr"]=.0251
    pairs.append(dict(pairs[0],scenario_protocol=False,delta_recall_low=.02))
    assert t.classify(tables)["branch"]=="A"
    pairs[1]["candidate_fpr"]=.025
    result=t.classify(tables)
    assert result["branch"]=="B" and result["observed_advantage_over"]==[t.BA]


def test_roundoff_guard_never_changes_strict_exceedance():
    y = np.arange(240)%2
    p = np.linspace(.01,.99,len(y))
    thresholds = t.ev.calibrate(y,p)
    archived = {t.v.M1:{str(a):np.nextafter(cut,-np.inf) for a,cut in thresholds.items()}}
    limits,checks = t.calibrate(y,{t.v.M1:(p,None)},archived)
    assert limits[t.v.M1]==thresholds
    assert all(row["boundary_changes_vs_stored_tau"]==1 and row["fp"]==row["budget"] for row in checks)


def test_degenerate_draws_continue_same_stream_for_both_classes():
    groups=np.arange(3)
    y=np.array([0,1,1])
    w,rejected=t.cluster_weights(groups,2,y,100)
    rng=np.random.default_rng(4002)
    original=rng.multinomial(3,np.full(3,1/3),size=300)
    valid=original[(original[:,0]>0)&(original[:,0]<3)]
    np.testing.assert_equal(w[1:],valid[:100])
    assert sum(rejected)>0 and w.shape==(101,3)
    with pytest.raises(ValueError,match="Both classes"):
        t.cluster_weights(groups,2,np.ones(3),100)
