"""Information boundary and censored meter feedback checks."""
import numpy as np

from wargame.learning.opponent import Day, Plant, paths, update


def test_opponent_templates_ignore_private_rival_wind():
    day = Day('test', np.full((5, 24), 8.), np.linspace(-10, 100, 24))
    plant = Plant(list('abcde'), np.full(5, 10.), np.full(5, 2.9),
                  np.full(5, 4.35), 30., .922, .922, 10., .001)
    changed_wind = day.W.copy()
    changed_wind[1:] = 0.
    thresholds = [[0, 30], [-5, 60]]

    np.testing.assert_allclose(
        paths(day, plant, 0, thresholds),
        paths(Day(day.date, changed_wind, day.price), plant, 0, thresholds),
    )


def test_meter_update_handles_exact_censored_and_uninformative_readings():
    predictions = np.array([5., 15.])
    assert update(.5, predictions, 0, 0, 10, 1) == .5
    assert update(.5, predictions, 5, 2.5, 10, 1) > .99
    assert update(.5, predictions, 5, 5, 10, 1) < .01
