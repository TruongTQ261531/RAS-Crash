"""QMF-adapted CPU comparator, independently implemented from Zhang et al.
(ICML 2023) with a local prior-history hinge and raw zero camera inputs.
"""
import torch
from torch import nn
from torch.nn import functional as F

MARGIN = 0.05
RANK_WEIGHT = 0.1
EPS = 1e-12


def normalize(history):
    span = history.max() - history.min()
    if span <= EPS:
        return torch.zeros_like(history)
    return (history - history.min()) / span


def fuse(imu, vis):
    confidence = 0.1 * torch.logsumexp(torch.stack((imu, vis), dim=1), dim=-1)
    # Neither detach nor normalize the two energies.
    return confidence[:, :1] * imu + confidence[:, 1:] * vis, confidence


def ranking(confidence, losses, counts):
    seen = counts > 0
    valid = seen[:, None] & seen[None, :] & ((losses[None, :] - losses[:, None]) > EPS)
    if not valid.any():
        return confidence.sum() * 0.
    gap = confidence[:, None] - confidence[None, :]
    return F.relu(MARGIN - gap[valid]).mean()


class HistoryTracker(nn.Module):
    def __init__(self, n_aug):
        super().__init__()
        self.register_buffer("counts", torch.zeros(n_aug, device="cpu", dtype=torch.long))
        self.register_buffer("means", torch.zeros(n_aug, 2, device="cpu", dtype=torch.float64))

    @torch.no_grad()
    def update(self, ids, losses):
        if not self.training:
            raise RuntimeError("History is frozen")
        if (ids.dtype != torch.long or ids.shape != (len(losses),)
                or ids.unique().numel() != len(ids) or (ids < 0).any()
                or (ids >= len(self.counts)).any()):
            raise ValueError("Expected distinct augmented training row IDs in range")
        self.counts[ids] += 1
        self.means[ids] += (losses.detach() - self.means[ids]) / self.counts[ids, None]


def head():
    return nn.Sequential(nn.Linear(64, 32, device="cpu"), nn.ReLU(),
                         nn.Linear(32, 2, device="cpu"))


class QMFAdapted(nn.Module):
    def __init__(self, n_aug):
        super().__init__()
        self.imu_head = head()
        self.vis_head = head()
        self.history = HistoryTracker(n_aug)

    def forward(self, imu, vis):
        if imu.device.type != "cpu" or vis.device.type != "cpu":
            raise ValueError("CPU only")
        zi, zv = self.imu_head(imu), self.vis_head(vis)
        fused, confidence = fuse(zi, zv)
        return zi, zv, fused, confidence

    def objective(self, imu, vis, labels, *, split, ids=None):
        """Validation has no row IDs and receives CE only. Forward is side-effect free."""
        train = split == "train"
        if (split not in {"train", "validation"} or train != self.training
                or train != (ids is not None)):
            raise ValueError("Only training batches must supply augmented row IDs")
        zi, zv, fused, c = self(imu, vis)
        ce = torch.stack([F.cross_entropy(z, labels, reduction="none")
                          for z in (zi, zv)], dim=1)
        rank = c.new_zeros(2)
        if train:
            h = self.history
            if ids.dtype != torch.long or (ids < 0).any() or (ids >= len(h.counts)).any():
                raise ValueError("Invalid training row IDs")
            rank = torch.stack([ranking(c[:, m], h.means[ids, m], h.counts[ids])
                                for m in range(2)])
            h.update(ids, ce)
        return ce.mean(0).sum() + F.cross_entropy(fused, labels) + RANK_WEIGHT * rank.sum(), rank
