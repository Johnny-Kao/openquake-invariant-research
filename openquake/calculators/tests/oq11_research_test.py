"""Research-only regressions for sparse realization loss curves."""
from functools import partial
from types import SimpleNamespace
from unittest import mock

import numpy
import pandas

from openquake.calculators import base
from openquake.calculators.export import export
from openquake.calculators.extract import extract
from openquake.calculators.post_risk import save_curve_stats
from openquake.calculators.tests import CalculatorTestCase
from openquake.qa_tests_data.event_based_risk import case_01
from openquake.risklib import scientific
from openquake.hazardlib import stats


class SparseRealizationTestCase(CalculatorTestCase):
    def test_oq11_native(self):
        self.run_calc(case_01.__file__, 'job_ins.ini',
                      collect_rlzs='false')
        ds = self.calc.datastore
        oq = ds['oqparam']
        weights = base.get_weights(oq, ds)
        numpy.testing.assert_allclose(weights, [.5, .5])
        counts = numpy.bincount(ds['events']['rlz_id'], minlength=2)
        assert (counts > 0).all(), counts
        curves = ds.read_df('aggcurves')
        stats_df = extract(ds, 'risk_stats/aggcurves')
        tags = [key.decode() if isinstance(key, bytes) else key
                for key in ds['agg_keys'][:]]
        agg_id = tags.index('A\tRM')
        control_id = tags.index('A\tRC')
        periods = list(curves.return_period.unique())
        stat_names = list(oq.hazard_stats())
        stat_idx = stat_names.index('mean')
        failures = []
        sparse_nonzero = 0

        for group_id in (agg_id, control_id):
            for lt in ('nonstructural', 'structural',
                       'structural+nonstructural_ins'):
                lid = scientific.LOSSID[lt]
                data = curves[(curves.agg_id == group_id) &
                              (curves.loss_id == lid)]
                stored = ds['agg_curves-stats/' + lt][group_id, stat_idx]
                for pi, rp in enumerate(periods):
                    rows = data[data.return_period == rp]
                    if rows.empty:
                        continue
                    vals = numpy.zeros(len(weights))
                    vals[rows.rlz_id.to_numpy()] = rows.loss.to_numpy()
                    if not numpy.isfinite(vals).all():
                        continue
                    expected = float(numpy.dot(vals, weights))
                    got = float(stored[pi, 0])
                    sel = stats_df[(stats_df.agg_id == group_id) &
                                   (stats_df.loss_type == lt) &
                                   (stats_df.return_period == rp) &
                                   (stats_df.stat == 'mean')]
                    assert len(sel) == 1
                    extracted = float(sel.loss.iloc[0])
                    numpy.testing.assert_allclose(
                        extracted, expected, rtol=1e-6, atol=1e-7)
                    if len(rows) < len(weights) and expected > 0:
                        sparse_nonzero += 1
                    print(f'OQ11 group={tags[group_id]!r} {lt} rp={rp} '
                          f'rows={len(rows)} expected={expected:.9g} '
                          f'stored={got:.9g} extracted={extracted:.9g}',
                          flush=True)
                    if not numpy.isclose(got, expected, rtol=1e-6,
                                         atol=1e-7):
                        failures.append((group_id, lt, rp, got, expected))

        assert sparse_nonzero, 'Fixture no longer has nonzero sparse curves'
        assert not failures, f'OQ11 stored mean discrepancies: {failures}'

        # Compare every stored statistic with the independent extraction
        # recomputed from the individual-realization aggcurves DataFrame.
        ep_fields = ds.get_attr('aggcurves', 'ep_fields')
        for row in stats_df.itertuples(index=False):
            values = row._asdict()
            rp_idx = periods.index(values['return_period'])
            s_idx = stat_names.index(values['stat'])
            stored = ds['agg_curves-stats/' + values['loss_type']][
                values['agg_id'], s_idx, rp_idx]
            for ep_idx, ep_field in enumerate(ep_fields):
                numpy.testing.assert_allclose(
                    stored[ep_idx], values[ep_field],
                    rtol=1e-6, atol=1e-7, equal_nan=True)

        # Verify the public CSV exporter preserves the same values and tags.
        csv_files = export(('aggcurves-stats', 'csv'), ds)
        assert csv_files, 'aggcurves-stats CSV exporter returned no files'
        assetcol = ds['assetcol']
        agg_values = assetcol.get_agg_values(oq.aggregate_by)
        full_agg_id = len(agg_values) - 1
        aggids, aggtags = assetcol.build_aggids(oq.aggregate_by)
        pairs = [([], stats_df.agg_id == full_agg_id)]
        for tagnames, agg_ids in zip(oq.aggregate_by, aggids):
            pairs.append((tagnames, numpy.isin(stats_df.agg_id, agg_ids)))
        assert len(csv_files) == len(pairs), (csv_files, pairs)

        for (tagnames, mask), filename in zip(pairs, csv_files):
            expected = stats_df[mask].copy()
            if tagnames:
                tagvalues = numpy.array(
                    [aggtags[agg_id] for agg_id in expected.agg_id])
                for n, name in enumerate(tagnames):
                    expected[name] = tagvalues[:, n]
            del expected['agg_id']
            actual = pandas.read_csv(filename, comment='#')
            sort_cols = [col for col in
                         ('return_period', 'loss_type', 'stat')
                         if col in expected.columns]
            expected = expected.sort_values(
                sort_cols, kind='mergesort').reset_index(drop=True)
            actual = actual.sort_values(
                sort_cols, kind='mergesort').reset_index(drop=True)
            assert list(actual.columns) == list(expected.columns)
            assert len(actual) == len(expected)
            for col in expected.columns:
                if pandas.api.types.is_numeric_dtype(expected[col]):
                    numpy.testing.assert_allclose(
                        actual[col].to_numpy(dtype=float),
                        expected[col].to_numpy(dtype=float),
                        rtol=1e-5, atol=1e-5, equal_nan=True)
                else:
                    assert actual[col].astype(str).tolist() == (
                        expected[col].astype(str).tolist())
            print(f'OQ11 CSV/datastore match: {filename}', flush=True)


def test_sparse_curve_statistics():
    # Missing rows are zeros; explicit NaNs are not missing rows.
    weights = numpy.array([.25, .75], numpy.float32)
    funcs = dict(mean=stats.mean_curve, std=stats.std_curve,
                 median=partial(stats.quantile_curve, .5))
    lid = scientific.LOSSID['structural']
    df = pandas.DataFrame(dict(
        agg_id=[0, 0, 0, 0], loss_id=[lid] * 4,
        return_period=[10, 20, 20, 30], rlz_id=[1, 0, 1, 1],
        loss=numpy.array([80, 20, 80, numpy.nan], numpy.float32)))
    oq = SimpleNamespace(
        loss_types=['structural'], ext_loss_types=['structural'],
        number_of_logic_tree_samples=0, hazard_stats=lambda: funcs)
    ds = mock.MagicMock()
    datasets = {'oqparam': oq, 'weights': weights,
                'exposure': mock.Mock()}
    ds.__getitem__.side_effect = datasets.__getitem__
    ds.read_df.return_value = df

    def create(name, dtype, shape):
        datasets[name] = numpy.zeros(shape, dtype)

    ds.create_dset.side_effect = create
    save_curve_stats(ds)
    out = datasets['agg_curves-stats/structural'][0, :, :, 0]
    numpy.testing.assert_allclose(out[:, :2], [
        [60, 65], [numpy.sqrt(1200), numpy.sqrt(675)], [80 / 3, 40]],
        rtol=1e-6)
    assert numpy.isnan(out[:, 2]).all()
