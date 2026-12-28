"""OQ-16 decision batch: fixed direct union vs native interpolation.

Timed native calculator kernels on one hosted runner; not production-scale
end-to-end timing. Positive fixed weights, same hazard and asset values.
Separately benchmark actual RiskComputer.output on reviewer fixture.
"""
import copy
import csv
import json
import platform
import statistics
import time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas
import scipy
from openquake.risklib import scientific, riskmodels
from openquake.risklib.tests.scientific_test import RiskComputerTestCase
from research import oq16_math_oracle as mo

METHODS = ('max_grid', 'direct_union', 'interpolated_union',
           'interpolated_once')

def clear_cache():
    scientific.VulnerabilityFunction.loss_ratio_exceedance_matrix.cache_clear()
    scientific.VulnerabilityFunction.mean_imls.cache_clear()

def test_kernel(vfs, grids, weights, hax, hp, values, method):
    union = tuple(sorted(set().union(*grids)))
    if method == 'max_grid':
        targets = [max(grids)] * len(grids)
    elif method == 'direct_union':
        targets = [union] * len(grids)
    else:
        targets = grids
    curves = [scientific.classical(vf, hax, hp.copy(), g, 1., 1.)
              for vf, g in zip(vfs, targets)]
    if method == 'interpolated_once':
        # Fair lower-cost interpolation variant, not a production patch.
        p = sum(w * np.interp(union, g, c[1], right=0.)
                for w, g, c in zip(weights, grids, curves))
        return riskmodels.rescale(np.array([[union, p]] * len(values)), values)
    native = [riskmodels.rescale(np.array([c] * len(values)), values)
              for c in curves]
    return scientific._combine_classical_curves(
        native, weights, targets, values)

def samples(run, methods, cold, repeats):
    records = defaultdict(list)
    for i in range(repeats):
        order = methods if i % 2 == 0 else methods[::-1]
        for method in order:
            clear_cache()
            if not cold:
                run(method)
            before = scientific.VulnerabilityFunction.loss_ratio_exceedance_matrix.cache_info()
            start_cpu = time.process_time()
            start = time.perf_counter()
            out = run(method)
            elapsed = time.perf_counter() - start
            cpu = time.process_time() - start_cpu
            after = scientific.VulnerabilityFunction.loss_ratio_exceedance_matrix.cache_info()
            records[method].append(dict(wall_ms=elapsed * 1000.,
                cpu_ms=cpu * 1000., points=out.shape[-1], nbytes=out.nbytes,
                nonfinite=int(np.count_nonzero(~np.isfinite(out['poe']))),
                hits=after.hits-before.hits, misses=after.misses-before.misses,
                average=float(scientific.average_loss(out[0]))
                if np.isfinite(out[0]['poe']).all() else None))
    return {m: dict(median_wall_ms=statistics.median(
                       r['wall_ms'] for r in rows),
                    median_cpu_ms=statistics.median(
                       r['cpu_ms'] for r in rows), samples=rows)
            for m, rows in records.items()}

def raw_fixtures():
    for name in ('reviewer_deterministic', 'lognormal_smooth', 'beta_smooth'):
        ms = mo.CASES[name]
        vfs = [mo.native_vf(m, f'{name}-{i}') for i, m in enumerate(ms)]
        yield name, vfs, [0.25, 0.75], mo.HAZ_X, mo.HAZ_P
    base = Path('openquake/qa_tests_data/classical_risk/case_lisa')
    root = ET.parse(base / 'vulnerability_structural.xml').getroot()
    ns = {'n': 'http://openquake.org/xmlns/nrml/0.5'}
    models = {}
    for vf in root.findall('.//n:vulnerabilityFunction', ns):
        im = vf.find('n:imls', ns)
        models[vf.attrib['id']] = (im.attrib['imt'],
            list(map(float, im.text.split())),
            list(map(float, vf.find('n:meanLRs', ns).text.split())),
            list(map(float, vf.find('n:covLRs', ns).text.split())),
            vf.attrib['dist'])
    groups = defaultdict(list)
    with open(base / 'taxonomy_mapping.csv') as f:
        for row in csv.DictReader(f):
            groups[row['taxonomy']].append(
                (row['conversion'], float(row['weight'])))
    hx = np.geomspace(.0005, 3, 25)
    hp = np.clip(-np.expm1(-.02*(hx/.1)**-1.6), 0., 1.-1e-12)
    for name in ('MUR/LWAL+DNO/H1-C', 'MUR/LWAL+DNO/H1-R',
                 'MUR/LWAL+DNO/H2-C'):
        group = groups[name]
        vfs = [scientific.VulnerabilityFunction(mid, *models[mid])
               for mid, w in group]
        for vf in vfs:
            vf.init()
        yield name, vfs, [w for _, w in group], hx, hp

def kernel_batch():
    results = []
    for name, vfs, weights, hx, hp in raw_fixtures():
        weights = np.asarray(weights)
        assert abs(sum(weights)-1) < 1.e-5
        for steps in ((1,) if name.startswith('MUR/') else (1, 4)):
            grids = [tuple(vf.mean_loss_ratios_with_steps(steps))
                     for vf in vfs]
            for n in (1, 1000):
                values = np.linspace(1., 2., n)
                def run(method):
                    return test_kernel(vfs, grids, weights, hx, hp,
                                       values, method)
                # Verify optimized interpolation reproduces prior interpolation.
                a, b = run('interpolated_union'), run('interpolated_once')
                np.testing.assert_allclose(a['poe'], b['poe'],
                                           equal_nan=True, rtol=1e-6)
                for cold in (True, False):
                    r = dict(group=name, steps=steps, assets=n,
                             cold=cold, native_points=[len(g) for g in grids],
                             methods=samples(run, METHODS, cold, 3 if cold else 7))
                    results.append(r)
                    print('KERNEL', json.dumps(r), flush=True)
    return results

def actual_batch():
    test = RiskComputerTestCase()
    crm = test._classical_model([dict(structural=[.05,.15,.30]),
                                 dict(structural=[.30,.60,.90])])
    crm.tmap_df = pandas.DataFrame(dict(taxi=0, country='?', peril='*',
                                       risk_id=['a','b'], weight=[.25,.75]))
    direct = scientific.RiskComputer._align_loss_ratios
    def no_align(rc):
        pass
    def max_align(rc):
        ratios = {lt: max(rm.loss_ratios[lt] for rm in rc.values())
                  for lt in rc.loss_types}
        for rid, rm in rc.items():
            if rm.loss_ratios != ratios:
                rc[rid] = copy.copy(rm)
                rc[rid].loss_ratios = ratios
    align = dict(max_grid=max_align, direct_union=direct,
                 interpolated_union=no_align)
    results = []
    for n in (1, 1000, 10000):
        assets = pandas.DataFrame({'value-structural': np.linspace(1.,2.,n)})
        def run(method):
            with patch.object(scientific.RiskComputer, '_align_loss_ratios',
                              align[method]):
                rc = scientific.RiskComputer(crm, 0)
                [out] = rc.output(assets, test.poes.copy())
                return out['structural']
        for cold in (True, False):
            r = dict(assets=n, cold=cold, methods=samples(
                run, METHODS[:3], cold, 5 if cold else 9))
            print('ACTUAL', json.dumps(r), flush=True)
            results.append(r)
    return results

if __name__ == '__main__':
    info = dict(platform=platform.platform(), cpu=platform.processor(),
                numpy=np.__version__, scipy=scipy.__version__)
    data = dict(environment=info, actual=actual_batch(), kernel=kernel_batch())
    Path('oq16_reviewer_cost.json').write_text(json.dumps(data, indent=2))
