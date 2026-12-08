"""Day-level statistics: moving-block bootstrap (block length 5 days) for paired daily differences."""
import numpy as np


def boot_ci(x, B=1000, block=5, alpha=0.05, seed=0, stat=np.mean):
    x = np.asarray(x, float)
    n = len(x)
    block = min(block, n)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block))
    starts = rng.integers(0, n - block + 1, (B, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(B, -1)[:, :n]
    vals = np.array([stat(x[i]) for i in idx])
    return np.quantile(vals, alpha / 2), np.quantile(vals, 1 - alpha / 2)
