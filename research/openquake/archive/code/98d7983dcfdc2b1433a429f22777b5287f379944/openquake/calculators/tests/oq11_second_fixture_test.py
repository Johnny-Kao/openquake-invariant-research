"""Research-only regressions for sparse realization loss curves."""

import numpy

from openquake.calculators import base
from openquake.calculators.export import export
from openquake.calculators.extract import extract
from openquake.calculators.tests import CalculatorTestCase
from openquake.qa_tests_data.event_based_risk import case_05
from openquake.risklib import scientific


class SecondFixtureTest(CalculatorTestCase):
    def test_case05_output_contract(self):
        self.run_calc(case_05.__file__, 'job.ini', collect_rlzs='false')
        ds = self.calc.datastore
        oq = ds['oqparam']
        weights = numpy.asarray(base.get_weights(oq, ds))
        assert len(weights) > 1
        numpy.testing.assert_allclose(weights.sum(), 1.)
        curves = ds.read_df('aggcurves')
        extracted = extract(ds, 'risk_stats/aggcurves')
        periods = list(curves.return_period.unique())
        names = list(oq.hazard_stats())
        fields = ds.get_attr('aggcurves', 'ep_fields')
        assert len(extracted) > 0
        checked = sparse = positive_sparse = 0
        for (aid, lid, rp), rows in curves.groupby(
                ['agg_id', 'loss_id', 'return_period']):
            lt = scientific.LOSSTYPE[lid]
            assert rows.rlz_id.is_unique
            vec = numpy.zeros(len(weights))
            vec[rows.rlz_id.to_numpy()] = rows.loss.to_numpy()
            if not numpy.isfinite(vec).all():
                continue
            expected = numpy.dot(vec, weights)
            stored = ds['agg_curves-stats/' + lt][
                aid, names.index('mean'), periods.index(rp), 0]
            numpy.testing.assert_allclose(stored, expected, rtol=1e-6,
                                          atol=1e-7)
            checked += 1
            if len(rows) < len(weights):
                sparse += 1
                positive_sparse += int(expected > 0)
        assert checked > 0
        for row in extracted.itertuples(index=False):
            v = row._asdict()
            stored = ds['agg_curves-stats/' + v['loss_type']][
                v['agg_id'], names.index(v['stat']),
                periods.index(v['return_period'])]
            for i, field in enumerate(fields):
                numpy.testing.assert_allclose(
                    stored[i], v[field], rtol=1e-6, atol=1e-7,
                    equal_nan=True)
        files = export(('aggcurves-stats', 'csv'), ds)
        assert len(files) == 1 + len(oq.aggregate_by)
        # This second fixture is an independent output-consistency control.
        # Its configured minimum_asset_loss threshold remains unchanged.
        print(f'CASE05 weights={weights.tolist()} mean_groups={checked} '
              f'sparse_groups={sparse} positive_sparse={positive_sparse} '
              f'extracted_rows={len(extracted)} csv_files={len(files)}',
              flush=True)
