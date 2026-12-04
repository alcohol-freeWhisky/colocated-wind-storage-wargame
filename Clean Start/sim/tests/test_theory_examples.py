"""The worked examples E1-E10 of EXPERIMENT_REPORT.md section 5.3 (engine outputs vs closed forms)."""
import pytest

from sim.theory_examples import examples

EX = examples()
A = pytest.approx


def test_E1_P1_S0():
    assert EX["E1_C"] == A(60.0)                       # lam * 2
    assert EX["E1_R"] == A(68.5714, abs=1e-3)
    assert EX["E1_R_marginal"] == A(35.0, abs=1e-2)    # lam(1-a) + p a, a = 0.5


def test_E2_S0_pays_reports():
    assert EX["E2_C_paid"] == A(180.0) and EX["E2_R_paid"] == A(180.0)   # lam (L - K)


def test_E3_P2_S2():
    assert EX["E3_C_p40"] == A(0.0)
    assert EX["E3_R_p40"] == A(8.5714, abs=1e-3) and EX["E3_R_p20"] == A(-8.5714, abs=1e-3)


def test_E4_E5_E6_channels():
    assert EX["E4_gain"] == A(20.0) and EX["E4_curtailed"] == A(1.0)    # (lam - p) * 1
    assert EX["E5_paid_honest"] == A(30.0) and EX["E5_gain"] == A(30.0)
    assert EX["E6_charged"] == A(1.0) and EX["E6_gain"] == A(40 * 0.922**2 - 10, abs=1e-3)   # V_s - p


def test_E7_P2c_role_split():
    assert EX["E7_(8, 4)"][:3] == (A(120.0), A(60.0), A(9.0))
    assert EX["E7_(8, 2)"][1] == A(80.0)                                 # +20 per MWh = lam - p
    assert EX["E7_(8, 0)"][3] is False                                   # pivotal: trigger lost
    assert EX["E7_(10, 0)"][1:3] == (A(120.0), A(6.0))


def test_E8_variant_I():
    assert EX["E8_spread"] == A(0.0)
    assert EX["E8a_paid"] == A(30.0) and EX["E8a_lost"] == A(2.0)
    assert EX["E8b_unpaid"] == A(1.0)


@pytest.mark.parametrize("z,fm,gain", [(1.0, 3, 6.0), (1.0, 4, 0.0), (1.0, 5, -6.0), (0.5, 3, 18.0)])
def test_E9_P3_C(z, fm, gain):
    assert EX[f"E9_z{z}_f{fm}"] == A(gain, abs=1e-9)


def test_E10_P3_R():
    assert EX["E10_p40"] == A(11.0, abs=1e-2) and EX["E10_p-20"] == A(-19.0, abs=1e-2)
