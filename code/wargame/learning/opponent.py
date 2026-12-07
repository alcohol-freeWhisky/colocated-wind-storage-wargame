"""Price-rule hypotheses and censored aggregate-request updates."""
from dataclasses import dataclass

import numpy as np
from scipy.special import expit, log_ndtr, logit


@dataclass
class Day:
    date: str
    W: np.ndarray
    price: np.ndarray


@dataclass
class Plant:
    names: list[str]
    N: np.ndarray
    P: np.ndarray
    E: np.ndarray
    K: float
    eta_c: float
    eta_d: float
    deg: float
    eps: float
    dt: float = 1.0


def direct_action(W, price, soc, P, E, command, ec, ed, remaining):
    """Positive command discharges, negative command charges; terminal-safe."""
    c=np.minimum(np.minimum(np.maximum(-command,0)*P,W),np.maximum(E-soc,0)/ec)
    floor=np.maximum(.5*E-ec*remaining,0)
    c=np.maximum(c,np.maximum(floor-soc,0)/ec)
    c=np.minimum(np.minimum(c,P),np.minimum(W,np.maximum(E-soc,0)/ec))
    d=np.where(c>1e-10,0,np.minimum(np.maximum(command,0)*P,ed*np.maximum(soc-floor,0)))
    r=np.where(price<0,W-c,0.)
    return c,d,r


def rule(price, thresholds):
    low, high = thresholds
    return np.where(price <= low, -1., np.where(price > high, 1., 0.))


def paths(day, p, i, thresholds):
    # Capacity-scaled own wind proxies. No current rival wind or SOC enters.
    rivals = np.arange(5) != i
    w = day.W[i] / p.N[i] * p.N[rivals, None]
    big = np.argmax(p.N[rivals])
    forecasts = []
    target_states = []
    for mode in range(2):
        s = .5 * p.E[rivals]
        requests = []
        states = []
        for t, price in enumerate(day.price):
            states.append(s[big])
            commands = np.full(len(s), rule(price, thresholds[0]))
            commands[big] = rule(price, thresholds[mode])
            rem = np.minimum(w[:, t+1:], p.P[rivals, None]).sum(axis=1)
            c, d, r = direct_action(w[:, t], price, s, p.P[rivals], p.E[rivals],
                                    commands, p.eta_c, p.eta_d, rem)
            requests.append((w[:, t] - c + d - r).sum())
            s = s + p.eta_c*c - d/p.eta_d
        forecasts.append(requests)
        target_states.append(states)
    return np.array(forecasts), np.array(target_states)


def update(prob, predictions, q, accepted, capacity, sigma):
    prior = .02 + .96 * prob
    if q <= 1e-8:
        return prior
    if q - accepted > 1e-8:
        inferred = capacity * q / accepted - q
        ll = -.5 * ((inferred - predictions) / sigma)**2
    else:
        ll = log_ndtr((capacity - q - predictions) / sigma)
    return expit(logit(prior) + ll[1] - ll[0])
