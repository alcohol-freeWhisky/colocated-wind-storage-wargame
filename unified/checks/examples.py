"""Hand checks of the worked examples in unified/FORMULATION_v0.md. Run: python3 unified/checks/examples.py"""
import numpy as np
from scipy.optimize import linprog

# Sec 3.4: proportional allocation, K^E = 100, requests 60 and 80.
q = np.array([60, 80.]); print("Sec 3.4 allocation:", (q * min(1, 100 / q.sum())).round(2))
# Sec 8.4 widget: H = 2 MW, tau = 1 h, eta_d = 0.922.
print("Sec 8.4 required energy B =", round(2 * 1 / 0.922, 4), "MWh")


def sec83(eta, floor, W2=10.0):
    """Two hours. t=1: price 100, no wind, discharge d1 <= P - H = 3. t=2: price 20, wind W2,
    charge c2 <= 5 to restore s_2 >= s_0 = 4. E = 10 (not stated in the proposal; not binding).
    max (100 - 10) d1 + 20 (W2 - r2 - c2)."""
    res = linprog([-(100 - 10), 20, 20],
                  A_ub=[[1 / eta, 0, 0], [1 / eta, -eta, 0], [0, 1, 1]], b_ub=[4 - floor, 0, W2],
                  bounds=[(0, 3), (0, 5), (0, None)], method="highs")
    return -res.fun, res.x[0]


for eta in (1.0, 0.922):
    B = 2 * 1 / eta
    (Jc, dc), (Jv, dv) = sec83(eta, B), sec83(eta, 0.0)
    print(f"Sec 8.3 eta={eta}: compliant d1={dc:.3f}, violating d1={dv:.3f}, G={Jv - Jc:.2f} $"
          f"  (per extra MWh: {(Jv - Jc) / (dv - dc):.2f} = 90 - 20/eta^2 = {90 - 20 / eta**2:.2f})")


def realize(W, c, r, d, KE):
    """Proposal eqs (12)-(16): proportional allocation, discharge kept first, wind curtailed first."""
    q = W - r - c + d; Q = q.sum(); a = 1.0 if Q <= KE else KE / Q
    x = a * q; dt = np.minimum(d, x); rt = W - c - (x - dt)
    return x, dt, rt


print("Realization rule R1 (wind curtailed first), two operators, W=(10,10), K^E=10:")
for d1 in (0.0, 3.0):
    x, dt, rt = realize(np.array([10, 10.]), np.zeros(2), np.zeros(2), np.array([d1, 0.]), 10)
    print(f"  op1 requests d={d1}: x={x.round(3)}, executed d={dt.round(3)}, total curtailed wind={rt.sum():.3f} MWh")
