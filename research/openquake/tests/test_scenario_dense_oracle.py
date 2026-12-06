"""Independent dense event oracle for upstream PR #12200."""
from types import SimpleNamespace

import numpy
import pandas
import pytest

from openquake.calculators.post_risk import compute_aggrisk


@pytest.mark.parametrize('missing', [0, 1, 2])
def test_scenario_dense_oracle(missing):
    weights = numpy.array([.2, .3, .5])
    counts = numpy.array([3, 5, 4])
    rlzs = numpy.repeat(numpy.arange(3), counts)
    event_weights = weights[rlzs] / counts[rlzs]
    probs = [.05, .15, .25, .4, .55, .75, .95, 1.]
    oq = SimpleNamespace(number_of_logic_tree_samples=0,
                         investigation_time=None, quantiles=probs,
                         calculation_mode='scenario_risk')
    rows = [(tag, rlz, 3, eid, float(7 * (eid + 1)))
            for tag in (0, 1) for eid, rlz in enumerate(rlzs)
            if tag == 1 or rlz != missing]
    df = pandas.DataFrame(rows, columns=[
        'agg_id', 'rlz_id', 'loss_id', 'event_id', 'loss'])
    _, quantiles, _, _ = compute_aggrisk(
        {'weights': weights}, oq, df, counts, [0, 1])
    for tag in (0, 1):
        dense = numpy.zeros(len(rlzs))
        part = df[df.agg_id == tag]
        dense[part.event_id] = part.loss
        expected = numpy.quantile(dense, probs, weights=event_weights,
                                  method='inverted_cdf')
        [row] = quantiles[quantiles.agg_id == tag].values
        print(f'SCENARIO missing={missing} tag={tag} '
              f'actual={row[2:].tolist()} expected={expected.tolist()}',
              flush=True)
        numpy.testing.assert_allclose(
            row[2:], expected, err_msg='SCENARIO_DENSE_ORACLE_MISMATCH')
