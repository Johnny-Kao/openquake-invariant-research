"""Research-only: adaptive model-local curve and real QA vulnerability probe."""
import csv
import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy

from research import oq16_math_oracle as mo
from openquake.risklib import scientific

grid_union = mo.grid_union
oracle_poe = mo.oracle_poe

def adaptive_curve(model,rates,tr,tol):
    native=grid_union([0.,1.],model['means'])
    right=[]
    for mu,cv in zip(model['means'],model['covs']):
        if cv==0 and 0<mu<1:
            right.append(float(np.nextafter(np.float32(mu),np.float32(np.inf))))
    x=np.array(grid_union(native,[v for v in right if 0<v<1]))
    for _ in range(30):
        y=oracle_poe(model,x,rates,tr)
        width=np.diff(x)
        frac=np.array([.25,.5,.75])
        probe=x[:-1,None]+width[:,None]*frac
        actual=oracle_poe(model,probe,rates,tr)
        linear=y[:-1,None]+(y[1:]-y[:-1])[:,None]*frac
        # Probabilities can jump between a threshold and its next F32 point.
        # Avoid pointwise refinement where two stored F32 knots already touch.
        f32adj=np.nextafter(x[:-1].astype('f4'),np.float32(np.inf)).astype(float)>=x[1:].astype('f4').astype(float)
        bad=(np.max(abs(actual-linear),axis=1)>tol)&~f32adj
        if not np.any(bad):
            return x,y
        x=np.sort(np.concatenate([x,probe[bad,1]]))
        if len(x)>200000:
            raise RuntimeError('point budget')
    raise RuntimeError('iteration budget')


def adaptive_native_evidence():
    results = []
    for tol in [1e-3, 1e-4, 1e-5]:
        summary = []
        for name, models in mo.CASES.items():
            for th, tr in [(1., 1.), (50., 1.), (1., 5.)]:
                rates = [mo.occurrence_rates(m, th) for m in models]
                refs = [mo.reference_area(m, r, tr)
                        for m, r in zip(models, rates)]
                cs = [adaptive_curve(m, r, tr, tol)
                      for m, r in zip(models, rates)]
                grids = [tuple(c[0]) for c in cs]
                native_curves = []
                for i, (m, r, g) in enumerate(zip(models, rates, grids)):
                    vf = mo.native_vf(m, f'{name}-{i}')
                    p = mo.native_poe(vf, g, m, r, th, tr)
                    c = np.zeros((1, len(g)), dtype=mo.DTYPE)
                    c['loss'][0] = g
                    c['poe'][0] = p
                    native_curves.append(c)
                areas = [scientific.average_loss(c[0])
                         for c in native_curves]
                for w in mo.WEIGHTS:
                    wt = np.array([1-w, w])
                    truth = wt @ refs
                    out = scientific._combine_classical_curves(
                        native_curves, wt, grids, np.ones(1))[0]
                    area = scientific.average_loss(out)
                    np.testing.assert_allclose(area, wt @ areas,
                                               rtol=2e-12, atol=2e-12)
                    fx = out['loss'].astype('f4').astype(float)
                    fy = out['poe'].astype('f4').astype(float)
                    err = abs(area-truth)
                    persisted_err = abs(np.trapezoid(fy, fx)-truth)
                    summary.append((err, persisted_err, len(out)))
        a = np.array(summary)
        result = dict(tolerance=tol, configurations=len(a),
                      mean_abs=float(a[:, 0].mean()),
                      max_abs=float(a[:, 0].max()),
                      max_f32_area_error=float(a[:, 1].max()),
                      median_points=float(np.median(a[:, 2])),
                      max_points=int(a[:, 2].max()))
        print('ADAPTIVE_NATIVE', json.dumps(result), flush=True)
        results.append(result)
    return results


def fixture_evidence():
    # Actual public QA vulnerability functions + taxonomy weights; this is
    # deliberately a synthetic hazard curve, not actual ESHM20 site hazard.
    base = Path('openquake/qa_tests_data/classical_risk/case_lisa')
    root = ET.parse(base / 'vulnerability_structural.xml').getroot()
    ns = {'n': 'http://openquake.org/xmlns/nrml/0.5'}
    models = {}
    for vf in root.findall('.//n:vulnerabilityFunction', ns):
        im = vf.find('n:imls', ns)
        models[vf.attrib['id']] = dict(
            means=list(map(float, vf.find('n:meanLRs', ns).text.split())),
            covs=list(map(float, vf.find('n:covLRs', ns).text.split())),
            distribution=vf.attrib['dist'],
            imls=list(map(float, im.text.split())), imt=im.attrib['imt'])
    groups = defaultdict(list)
    with open(base / 'taxonomy_mapping.csv') as f:
        for row in csv.DictReader(f):
            groups[row['taxonomy']].append(
                (row['conversion'], float(row['weight'])))
    mo.HAZ_X = np.geomspace(.0005, 3, 25)
    mo.HAZ_P = np.clip(-np.expm1(-.02*(mo.HAZ_X/.1)**-1.6),
                       0., 1.-1e-12)
    results = []
    for name in ['MUR/LWAL+DNO/H1-C', 'MUR/LWAL+DNO/H2-C',
                 'MUR/LWAL+DNO/H1-R']:
        group = groups[name]
        ms = [models[m] for m, _ in group]
        weights = np.array([w for _, w in group])
        rates = [mo.occurrence_rates(m, 1.) for m in ms]
        vfs = [scientific.VulnerabilityFunction(
            mid, m['imt'], m['imls'], m['means'], m['covs'],
            m['distribution']) for (mid, _), m in zip(group, ms)]
        for vf in vfs:
            vf.init()
        grids = [tuple(vf.mean_loss_ratios_with_steps(1)) for vf in vfs]
        union = grid_union(*grids)
        ref = float(weights @ [mo.reference_area(m, r, 1.)
                               for m, r in zip(ms, rates)])
        native = {}
        diagnostic = []
        for grid in set(grids + [union]):
            outputs = []
            for vf, m, r in zip(vfs, ms, rates):
                p = scientific.classical(
                    vf, mo.HAZ_X, mo.HAZ_P.copy(), grid, 1., 1.)[1]
                q = oracle_poe(m, grid, r, 1.)
                finite = np.isfinite(p) & np.isfinite(q)
                diagnostic.append(dict(model=vf.id,
                    grid_points=len(grid), native_nonfinite=int(
                        np.count_nonzero(~np.isfinite(p))),
                    oracle_nonfinite=int(np.count_nonzero(~np.isfinite(q))),
                    max_abs_difference=float(np.max(abs(p[finite]-q[finite])))
                    if np.any(finite) else None))
                outputs.append(p)
            native[grid] = outputs
        original = []
        for i, grid in enumerate(grids):
            c = np.zeros((1, len(grid)), mo.DTYPE)
            c['loss'][0] = grid
            c['poe'][0] = native[grid][i]
            original.append(c)
        interp = scientific._combine_classical_curves(
            original, weights, grids, np.ones(1))[0]
        old_grid = max(grids)
        variants = dict(
            old=scientific.average_loss(np.array([
                old_grid, weights @ native[old_grid]])),
            fixed_direct=scientific.average_loss(np.array([
                union, weights @ native[union]])),
            interpolated=scientific.average_loss(interp),
            gauss16=weights @ [mo.gauss_area(m, r, 1., union, 16)
                               for m, r in zip(ms, rates)])
        result = dict(group=name, weights=weights.tolist(),
                      oracle=ref, values={k: float(v) if np.isfinite(v)
                                         else None for k,v in variants.items()},
                      diagnostics=diagnostic)
        print('FIXTURE_NATIVE', json.dumps(result), flush=True)
        results.append(result)
    print('SCIPY', scipy.__version__, flush=True)
    return results


if __name__ == '__main__':
    adaptive = adaptive_native_evidence()
    fixtures = fixture_evidence()
    Path('oq16_oracle_followup.json').write_text(json.dumps(
        dict(scipy=scipy.__version__, adaptive=adaptive, fixture=fixtures),
        indent=2))
