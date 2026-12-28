"""Research-only: confirm concentrated Beta reachability in real case_lisa.

Run identical hazard/risk QA, no synthetic hazard and no altered XML inputs.
Separately inspect actual native calls, stored curves (exclude NaN padding),
and stored average losses. Nonfinite findings are diagnostic, not green tests.
"""
import json
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import scipy
from openquake.calculators.tests import CalculatorTestCase
from openquake.qa_tests_data.classical_risk import case_lisa
from openquake.risklib import scientific


def finite_json(x):
    a = np.asarray(x)
    if a.ndim:
        return [finite_json(v) for v in a]
    f = float(a)
    return f if np.isfinite(f) else None


def decode(x):
    if isinstance(x, bytes):
        return x.decode()
    return str(x)


class BetaReachabilityTest(CalculatorTestCase):
    def test_case_lisa_datastore(self):
        records = []
        original = scientific.classical

        def trace(vf, imls, poes, ratios, th, tr):
            out = original(vf, imls, poes, ratios, th, tr)
            bad = np.flatnonzero(~np.isfinite(out[1]))
            if len(bad):
                mat = vf.loss_ratio_exceedance_matrix(tuple(ratios))
                cells = np.argwhere(~np.isfinite(mat))
                problem = [{
                    'row': int(row), 'col': int(col),
                    'ratio': float(ratios[row]),
                    'mean': float(vf.mean_loss_ratios[col]),
                    'stddev': float(vf._stddevs[col]),
                    'cov': float(vf.covs[col]),
                    'iml': float(vf.imls[col]),
                } for row, col in cells[:20]]
            else:
                problem = []
            records.append(dict(
                model=vf.id, imt=vf.imt, points=len(ratios),
                unique_points=len(set(ratios)),
                contains_1e8=bool(any(np.isclose(r, 1.e-8, rtol=1.e-6,
                                                atol=0.) for r in ratios)),
                hazard_range=[float(min(poes)), float(max(poes))],
                bad_points=finite_json(out[0][bad]),
                bad_count=int(len(bad)),
                matrix_bad=problem))
            return out

        with patch.object(scientific, 'classical', trace):
            self.run_calc(case_lisa.__file__, 'job_haz.ini,job_risk.ini',
                          concurrent_tasks='4')
        ds = self.calc.datastore
        assets = self.calc.assetcol
        ids = [decode(x) for x in assets['id']]
        taxonomies = [decode(assets.tagcol.taxonomy[int(x)])
                      for x in assets['taxonomy']]
        av = ds['avg_losses-stats/structural'][:]
        lc = ds['loss_curves-stats'][:]['structural']
        # Padding uses both missing loss coordinate and missing probability;
        # only invalid probability at a real coordinate counts as a defect.
        valid = np.isfinite(lc['losses'])
        bad_mask = valid & ~np.isfinite(lc['poes'])
        rows = []
        for a, (aid, tax) in enumerate(zip(ids, taxonomies)):
            rows.append(dict(
                aid=aid, taxonomy=tax, stats_points=int(valid[a].sum()),
                bad_poe=int(bad_mask[a].sum()),
                bad_loss_coordinates=finite_json(lc['losses'][a][bad_mask[a]]),
                average_loss=finite_json(av[a]),
                bad_average=int(np.count_nonzero(~np.isfinite(av[a])))))
        output = dict(
            label=os.environ['OQ16_VARIANT'],
            scipy=scipy.__version__, numpy=np.__version__,
            actual_call_count=len(records), records=records, assets=rows,
            affected_curve_assets=sum(a['bad_poe'] > 0 for a in rows),
            affected_average_assets=sum(a['bad_average'] > 0 for a in rows),
            total_assets=len(rows),
            nonfinite_raw_calls=sum(r['bad_count'] > 0 for r in records))
        assert records, 'native risk instrumentation did not execute'
        assert len(rows) == len(av) and rows, 'missing stored risk results'
        assert any(a['taxonomy'] == 'MUR/LWAL+DNO/H2-C' for a in rows)
        print('BETA_SUMMARY', json.dumps({k:v for k,v in output.items()
                                         if k not in ('records','assets')}))
        print('BETA_ASSETS', json.dumps([r for r in rows if r['bad_poe'] or
                                          r['bad_average'] or
                                          r['taxonomy']=='MUR/LWAL+DNO/H2-C']))
        print('BETA_RAW', json.dumps([r for r in records if r['bad_count']][:4]))
        Path('oq16-beta-' + output['label'] + '.json').write_text(
            json.dumps(output, indent=2))
        ds.close()
