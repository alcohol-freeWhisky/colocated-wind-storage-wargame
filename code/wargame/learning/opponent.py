"""Price-rule hypotheses and censored aggregate-request updates."""
import numpy as np
from scipy.special import log_ndtr, expit, logit
from .control import direct_action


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
