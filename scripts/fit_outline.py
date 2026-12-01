"""Fit outline control points to an averaged letter by differentiable drawing (the DiffVG idea,
written directly in PyTorch). Run with the kraken venv's Python:

  python (with PyTorch) fit_outline.py <npz> [<npz> ...]   -> <id>_fit.npz

Input from outline_trial.py prep: the averaged density `a`, its area-matched threshold `thr`, and
a coarse potrace outline (B_*). The target is the average's own edge, sub-pixel: near the edge
the signed distance to the threshold level is about (a - thr) / |grad a|, so the target coverage
is sigmoid of that over TAU. The outline is drawn the same way: each cubic sampled, the distance
from every pixel to the polyline, the sign from even-odd crossings, coverage = sigmoid(-sd / TAU).
Loss: squared coverage error over a band around the edge, plus a smoothness term holding smooth
joins tangent-continuous (corners are free), plus a small term against collapsed handles.
"""
import sys
import numpy as np
import torch

TAU = 0.8          # edge softness, working-grid px
STEPS = 500
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def bez(P, k):
    t = torch.linspace(0, 1, k + 1, device=P.device)[:-1, None, None]
    p0, c1, c2, p1 = P[:, 0], P[:, 1], P[:, 2], P[:, 3]
    pts = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p1   # k, S, 2
    return pts.permute(1, 0, 2)   # S, k, 2


def fit(path):
    z = np.load(path)
    a = torch.tensor(z["a"], device=DEV); thr = float(z["thr"])
    segs = torch.tensor(z["B_segs"], device=DEV); corner = torch.tensor(z["B_corner"], device=DEV)
    ids = torch.tensor(z["B_ids"], device=DEV)
    S = len(segs)
    # free parameters: each segment's start point and two handles; a segment's end is the next
    # segment's start in the same contour, so joins stay closed
    nxt = torch.arange(S, device=DEV) + 1
    for c in ids.unique():
        w = torch.where(ids == c)[0]; nxt[w[-1]] = w[0]
    start = segs[:, 0].clone().requires_grad_(True)
    hand = segs[:, 1:3].clone().requires_grad_(True)
    # pixels: a random sample (up to 60k) of a band around the edge
    gy, gx = torch.gradient(a)
    gm = torch.sqrt(gx ** 2 + gy ** 2) + 1e-4
    sd_t = ((a - thr) / gm).clamp(-6, 6)
    band = (sd_t.abs() < 5) & (gm > 1e-3)
    ys, xs = torch.where(band)
    keep = torch.randperm(len(ys), device=DEV)[: 60000]
    ys, xs = ys[keep], xs[keep]
    pix = torch.stack([xs, ys], 1).float()
    target = torch.sigmoid(sd_t[ys, xs] / TAU)
    opt = torch.optim.Adam([start, hand], lr=0.25)
    for it in range(STEPS):
        P = torch.stack([start, hand[:, 0], hand[:, 1], start[nxt]], 1)
        pts = bez(P, 12).reshape(-1, 2)                     # polyline, segment by segment
        sid = torch.arange(S, device=DEV).repeat_interleave(12)
        nxtp = torch.roll(pts, -1, 0)
        last = torch.arange(S, device=DEV) * 12 + 11        # last sample of each segment -> start of next
        nxtp[last] = start[nxt]
        e = nxtp - pts
        # distance pixel -> each polyline edge (chunked)
        dmin = torch.full((len(pix),), 1e9, device=DEV); cross = torch.zeros(len(pix), device=DEV)
        for c0 in range(0, len(pts), 512):
            p0, ee = pts[c0:c0 + 512], e[c0:c0 + 512]
            v = pix[:, None, :] - p0[None]
            t = ((v * ee[None]).sum(-1) / ((ee ** 2).sum(-1)[None] + 1e-9)).clamp(0, 1)
            d = ((v - t[..., None] * ee[None]) ** 2).sum(-1)
            dmin = torch.minimum(dmin, d.min(1).values)
            with torch.no_grad():   # even-odd crossings of a ray to +x
                y0, y1 = p0[None, :, 1], (p0 + ee)[None, :, 1]
                spans = (y0 <= pix[:, None, 1]) != (y1 <= pix[:, None, 1])
                xc = p0[None, :, 0] + (pix[:, None, 1] - y0) / (y1 - y0 + 1e-9) * ee[None, :, 0]
                cross += (spans & (xc > pix[:, None, 0])).sum(1)
        inside = (cross % 2 == 1).float()
        sd = torch.sqrt(dmin + 1e-9) * (1 - 2 * inside)
        cov = torch.sigmoid(-sd / TAU)
        loss_fit = ((cov - target) ** 2).mean()
        # smooth joins: tangent out of segment i's end == tangent into segment nxt[i]
        tin = P[:, 3] - P[:, 2]; tout = P[nxt, 1] - P[nxt, 0]
        cos = (tin * tout).sum(1) / (tin.norm(dim=1) * tout.norm(dim=1) + 1e-6)
        smooth = ~(corner | corner[nxt])
        loss_sm = ((1 - cos) * smooth).sum() / max(1, int(smooth.sum()))
        handle = (torch.relu(2.0 - tin.norm(dim=1)) + torch.relu(2.0 - tout.norm(dim=1))).mean()
        loss = loss_fit + 0.02 * loss_sm + 0.001 * handle
        opt.zero_grad(); loss.backward(); opt.step()
        if it % 100 == 0 or it == STEPS - 1:
            print(f"{path}: step {it} fit {loss_fit.item():.5f} smooth {loss_sm.item():.4f}")
    P = torch.stack([start, hand[:, 0], hand[:, 1], start[nxt]], 1).detach().cpu().numpy()
    np.savez(path.replace(".npz", "_fit.npz"), segs=P)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fit(p)
