"""Synthetic CPU checks for QMF-adapted."""
import inspect
import json
import os
from pathlib import Path
from time import perf_counter_ns

import pytest
import torch
from torch.nn import functional as F

from qaf_sv import qmf_adapted as q


@pytest.fixture(autouse=True)
def cpu():
    threads = torch.get_num_threads()
    torch.set_num_threads(1)
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(42)
        yield
    torch.set_num_threads(threads)


def test_raw_fusion_and_gradient():
    a, b = [torch.randn(16, 2, requires_grad=True) for _ in range(2)]
    z, c = q.fuse(a, b)
    expected = sum(.1 * x.logsumexp(-1, keepdim=True) * x for x in (a, b))
    torch.testing.assert_close(z, expected, atol=1e-6, rtol=0)
    assert not torch.allclose(c.sum(1), torch.ones(16))
    c.retain_grad()
    z.sum().backward()
    for m, x in enumerate((a, b)):
        torch.testing.assert_close(c.grad[:, m], x.sum(1))
        assert not torch.allclose(x.grad, c[:, m:m+1].expand_as(x))


def test_rank_direction_margin_and_skip():
    c = torch.tensor([.1, .2, .9, .2], requires_grad=True)
    losses = torch.tensor([0., 1., 2., 1.+5e-13], dtype=torch.double)
    n = torch.tensor([1, 2, 0, 3])
    loss = q.ranking(c, losses, n)
    assert loss.item() == pytest.approx(.15)
    loss.backward()
    torch.testing.assert_close(c.grad, torch.tensor([-1., .5, 0., .5]))
    assert q.ranking(torch.tensor([.05, 0.]), losses[:2], n[:2]) == 0


def batch():
    return torch.randn(4, 64), torch.randn(4, 64), torch.tensor([0, 1, 1, 0])


def test_prior_history_and_eval_freeze():
    model = q.QMFAdapted(8)
    h = model.history
    ids = torch.tensor([5, 3, 0, 7])
    x, v, y = batch()
    zi, zv, z, c = model(x, v)
    ce = lambda a: F.cross_entropy(a, y, reduction="none")
    current = torch.stack([ce(zi), ce(zv)], 1)
    prior = c.detach().argsort(0).argsort(0).double()
    h.update(ids, prior)
    expected = torch.stack([q.ranking(c[:, i], prior[:, i], torch.ones(4))
                            for i in range(2)])
    assert (expected > 0).all()
    total, rank = model.objective(x, v, y, split="train", ids=ids)
    torch.testing.assert_close(rank, expected)
    torch.testing.assert_close(total, current.mean(0).sum()+ce(z).mean()+.1*expected.sum())
    torch.testing.assert_close(h.means[ids], (prior + current)/2, atol=0, rtol=0)
    assert h.counts.tolist() == [2, 0, 0, 2, 0, 2, 0, 2]
    assert not h.means.requires_grad
    for bad in (-1, 8, 3):
        with pytest.raises(ValueError):
            model.objective(x, v, y, split="train", ids=torch.tensor([bad, 3, 0, 7]))
    saved = [b.clone() for b in h.buffers()]
    model.eval()
    model.objective(x, v, y, split="validation")
    with pytest.raises(ValueError):
        model.objective(x, v, y, split="train", ids=ids)
    assert all(torch.equal(a, b) for a, b in zip(saved, h.buffers()))


@pytest.mark.parametrize("tied", [False, True])
def test_first_or_tied(tied):
    model = q.QMFAdapted(4)
    ids = torch.arange(4)
    if tied:
        model.history.update(ids, torch.ones(4, 2))
    loss, rank = model.objective(*batch(), split="train", ids=ids)
    assert torch.isfinite(loss) and not rank.any()
    loss.backward()
    assert all(torch.isfinite(p.grad).all() for p in model.parameters())
    assert torch.equal(q.normalize(torch.ones(4)), torch.zeros(4))


def test_raw_zero_input():
    model = q.QMFAdapted(4).eval()
    x, v, _ = batch()
    v.zero_()
    a, b, z, c = model(x, v)
    assert torch.equal(b, model.vis_head(v))
    assert torch.equal(z, q.fuse(a, b)[0]) and torch.isfinite(z).all()
    assert c[:, 1].abs().min() > 0


def fit(n):
    torch.manual_seed(42)
    y = torch.arange(n) % 2
    x, v = [torch.randn(n, 64) * .2 + (2*y[:, None]-1) for _ in range(2)]
    model = q.QMFAdapted(n)
    opt = torch.optim.Adam(model.parameters(), lr=.001)
    losses = []

    def finite(_, inputs, outputs):
        assert all(t.device.type == "cpu" and torch.isfinite(t).all() for t in outputs)

    model.register_forward_hook(finite)
    start = perf_counter_ns()
    for _ in range(10):
        epoch = 0.
        for ids in torch.randperm(n).split(256):
            opt.zero_grad()
            loss, rank = model.objective(x[ids], v[ids], y[ids], split="train", ids=ids)
            assert torch.isfinite(loss) and torch.isfinite(rank).all()
            loss.backward()
            assert all(torch.isfinite(p.grad).all() for p in model.parameters())
            opt.step()
            epoch += loss.item() * len(ids)
        losses.append(epoch/n)
    elapsed = perf_counter_ns() - start
    assert losses[-1] < losses[0] and (model.history.counts == 10).all()
    return losses, model.state_dict(), elapsed


def test_cpu_determinism():
    assert ".cuda(" not in inspect.getsource(q)
    a, first, _ = fit(512)
    b, second, _ = fit(512)
    assert a == b
    for key in first:
        assert torch.equal(first[key].view(torch.uint8), second[key].view(torch.uint8))


def test_cpu_cost():
    assert torch.get_num_threads() == 1
    losses, _, ns = fit(11750)
    if dest := os.environ.get("QMF_PREFLIGHT_TIMING"):
        Path(dest).write_text(json.dumps(dict(rows=11750, epochs=10, batch_size=256,
            threads=1, wall_ns=ns, wall_seconds=ns/1e9, epoch_losses=losses,
            torch_version=torch.__version__,
            scope="One synthetic training loop including finite checks only. "
                  "No deployment latency or real-data performance evidence.")))
