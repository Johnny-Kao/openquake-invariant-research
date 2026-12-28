"""OQ-16 research: conditional on the Engine's fixed hazard discretization.

Independent loss-axis oracle (not a physical-earthquake population oracle).
All cases integrate over [0, 1], the native loss-ratio domain in these fixtures.
No regression references are regenerated. Research-only, not PR content.
"""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.special import betaincc, ndtr
from numpy.polynomial.legendre import leggauss

from openquake.risklib import scientific

HAZ_X = np.array([.01, .05, .1, .2, .4, .8])
HAZ_P = np.array([.9, .8, .6, .3, .1, .01])
WEIGHTS = [0., 1e-6, .01, .25, .5, .75, .99, 1 - 1e-6, 1.]
STEPS = [1, 2, 4, 8, 16, 32, 64]
DTYPE = np.dtype([('loss', 'f8'), ('poe', 'f8')])
BASE_A = [.05, .15, .30]
BASE_B = [.30, .60, .90]


def spec(means, cov, dist='LN', imls=None):
    if isinstance(cov, (float, int)):
        cov = [cov] * len(means)
    if imls is None:
        imls = [.1, .2, .4, .8][:len(means)]
    return dict(means=means, covs=cov, distribution=dist, imls=imls)


CASES = {
    'reviewer_deterministic': (spec(BASE_A, 0.), spec(BASE_B, 0.)),
    'deterministic_overlap': (
        spec([.01, .32, .80], 0.), spec([.12, .40, .79], 0.)),
    'lognormal_smooth': (
        spec(BASE_A, .30), spec(BASE_B, .30)),
    'beta_smooth': (
        spec(BASE_A, .20, 'BT'), spec(BASE_B, .20, 'BT')),
    'near_deterministic_ln': (
        spec(BASE_A, .01), spec(BASE_B, .01)),
    'mixed_zero_and_positive_cov': (
        spec([.03, .16, .34], [0., .35, 0.]),
        spec([.24, .56, .85], [.25, 0., .20], 'BT')),
    'different_imls_and_resolution': (
        spec([.04, .22, .58], .25, imls=[.08, .22, .48]),
        spec([.12, .37, .63, .88], .20, 'BT',
             imls=[.07, .15, .35, .65])),
    'zero_mean_and_endpoint': (
        spec([0., .18, .65], [0., .3, .25]),
        spec([.10, .50, 1.], [0., .2, 0.], 'BT')),
}


def occurrence_rates(model, time_haz):
    # Independent transcription of fixed IML-bin hazard contract.
    imls = np.array(model['imls'])
    edges = np.concatenate((
        [max(0., imls[0] - (imls[1] - imls[0]) / 2)],
        (imls[:-1] + imls[1:]) / 2,
        [imls[-1] + (imls[-1] - imls[-2]) / 2]))
    frequencies = -np.log1p(-np.interp(edges, HAZ_X, HAZ_P)) / time_haz
    return frequencies[:-1] - frequencies[1:]


def oracle_poe(model, x, rates, time_risk):
    # No scientific.classical, LREM, mean_imls, average_loss or engine
    # survival helper is used by this reference.
    x = np.asarray(x, dtype=float)
    frequency = np.zeros_like(x)
    for mu, cv, rate in zip(model['means'], model['covs'], rates):
        if mu == 0:
            sf = np.zeros_like(x)
        elif cv == 0:
            sf = (x <= mu).astype(float)
        elif model['distribution'] == 'LN':
            sigma2 = np.log1p(cv * cv)
            z = (np.log(mu) - sigma2 / 2 -
                 np.log(np.maximum(x, np.finfo(float).tiny))) / np.sqrt(sigma2)
            sf = np.where(x <= 0, 1., ndtr(z))
        else:
            var = (mu * cv) ** 2
            concentration = mu * (1 - mu) / var - 1
            sf = betaincc(mu * concentration,
                          (1 - mu) * concentration, np.clip(x, 0., 1.))
        frequency += rate * sf
    return -np.expm1(-time_risk * frequency)


def grid_union(*grids):
    return tuple(sorted(set().union(*grids)))


def reference_area(model, rates, time_risk):
    # Integrate on each side of deterministic discontinuities explicitly.
    breaks = grid_union([0., 1.], model['means'])
    def f(x):
        return float(oracle_poe(model, x, rates, time_risk))
    total = sum(quad(f, a, b, epsabs=1e-12, epsrel=1e-11,
                     limit=200)[0] for a, b in zip(breaks, breaks[1:]))
    if not any(model['covs']):
        exact = sum((b - a) * f((a + b) / 2)
                    for a, b in zip(breaks, breaks[1:]))
        np.testing.assert_allclose(total, exact, atol=1e-12, rtol=1e-12)
    return total


def native_vf(model, name):
    vf = scientific.VulnerabilityFunction(
        name, 'PGA', model['imls'], model['means'], model['covs'],
        model['distribution'])
    vf.init()
    return vf


def native_poe(vf, grid, model, rates, th, tr):
    actual = scientific.classical(
        vf, HAZ_X, HAZ_P.copy(), tuple(grid), th, tr)[1]
    expected = oracle_poe(model, np.asarray(grid), rates, tr)
    np.testing.assert_allclose(actual, expected, atol=2e-12, rtol=2e-11)
    return actual


def method_result(grid, poe, truth, dense_x, dense_p):
    grid = np.asarray(grid)
    area = float(scientific.average_loss(np.array([grid, poe])))
    approximate = np.interp(dense_x, grid, poe)
    return dict(value=area, abs_area_error=abs(area - truth),
                rel_area_error=abs(area - truth) / max(abs(truth), 1e-15),
                max_dense_poe_error=float(np.max(abs(approximate-dense_p))),
                mean_dense_poe_error=float(np.mean(abs(approximate-dense_p))),
                points=len(grid))


def gauss_area(model, rates, tr, grid, order):
    # A candidate integral evaluation, independent of native trapezoid.
    # Never sample precisely at a jump; intervals include all native means.
    nodes, coeffs = leggauss(order)
    left, right = np.asarray(grid[:-1]), np.asarray(grid[1:])
    half = (right - left) / 2
    x = (right + left)[:, None] / 2 + half[:, None] * nodes
    return float(np.dot(half, oracle_poe(model, x, rates, tr) @ coeffs))


def sweep_case(name, models, th, tr):
    rates = [occurrence_rates(m, th) for m in models]
    vfs = [native_vf(m, f'{name}-{i}') for i, m in enumerate(models)]
    refs = [reference_area(m, r, tr) for m, r in zip(models, rates)]
    dense_x = np.linspace(0., 1., 4001)
    dense_curves = [oracle_poe(m, dense_x, r, tr)
                    for m, r in zip(models, rates)]
    rows = []
    for steps in STEPS:
        grids = [tuple(vf.mean_loss_ratios_with_steps(steps)) for vf in vfs]
        union = grid_union(*grids)
        sampled = {}
        for grid in set(grids + [union]):
            sampled[grid] = [native_poe(vf, grid, m, r, th, tr)
                             for vf, m, r in zip(vfs, models, rates)]
        original_curves = []
        for i, grid in enumerate(grids):
            curve = np.zeros((1, len(grid)), DTYPE)
            curve['loss'][0] = grid
            curve['poe'][0] = sampled[grid][i]
            original_curves.append(curve)
        gauss = {order: [gauss_area(m, r, tr, union, order)
                          for m, r in zip(models, rates)]
                 for order in [4, 8, 16]}
        for w in WEIGHTS:
            weights = np.array([1-w, w])
            active = [g for g, wt in zip(grids, weights) if wt != 0]
            max_grid = max(active)
            active_union = grid_union(*active)
            truth = float(weights @ refs)
            dense_p = weights @ dense_curves
            methods = {
                'old_max': (max_grid, weights @ sampled[max_grid]),
                'fixed_direct_union': (union, weights @ sampled[union]),
                'active_direct_union': (
                    active_union, weights @ sampled[active_union]),
            }
            actual = scientific._combine_classical_curves(
                original_curves, weights, grids, np.ones(1))[0]
            methods['scoped_interpolated_union'] = (
                actual['loss'], actual['poe'])
            exact_native_approx = sum(
                wt * scientific.average_loss(c[0])
                for wt, c in zip(weights, original_curves))
            np.testing.assert_allclose(
                scientific.average_loss(actual), exact_native_approx,
                atol=2e-12, rtol=2e-12)
            for method, (g, p) in methods.items():
                result = method_result(g, p, truth, dense_x, dense_p)
                rows.append(dict(case=name, hazard_time=th, risk_time=tr,
                                 steps=steps, weight_b=w, method=method,
                                 oracle=truth, **result))
            for order, integrals in gauss.items():
                area = float(weights @ integrals)
                rows.append(dict(case=name, hazard_time=th, risk_time=tr,
                                 steps=steps, weight_b=w,
                                 method=f'gauss{order}_integral_only',
                                 oracle=truth, value=area,
                                 abs_area_error=abs(area-truth),
                                 rel_area_error=abs(area-truth)
                                 / max(truth, 1e-15),
                                 max_dense_poe_error=None,
                                 mean_dense_poe_error=None,
                                 points=(len(union)-1)*order))
    return refs, rows


def summary(rows):
    result = []
    for steps in STEPS:
        for method in sorted({r['method'] for r in rows}):
            selected = [r for r in rows if r['steps'] == steps
                        and r['method'] == method]
            err = np.array([r['abs_area_error'] for r in selected])
            rel = np.array([r['rel_area_error'] for r in selected])
            dense = [r['mean_dense_poe_error'] for r in selected
                     if r['mean_dense_poe_error'] is not None]
            result.append(dict(steps=steps, method=method,
                               cases=len(selected), mean_abs=float(err.mean()),
                               max_abs=float(err.max()),
                               median_rel=float(np.median(rel)),
                               max_rel=float(rel.max()),
                               mean_dense_poe_error=float(np.mean(dense))
                               if dense else None))
    return result


def main():
    rows, refs = [], {}
    for case, models in CASES.items():
        for th, tr in [(1., 1.), (50., 1.), (1., 5.)]:
            key = f'{case}/{th:g}/{tr:g}'
            refs[key], batch = sweep_case(case, models, th, tr)
            rows.extend(batch)
            print('oracle/native nodes verified:', key, refs[key], flush=True)
    agg = summary(rows)
    reviewer = [r for r in rows if r['case'] == 'reviewer_deterministic'
                and r['hazard_time'] == r['risk_time'] == 1.
                and r['steps'] == 1 and r['weight_b'] in (0., 1e-6, .5, 1.)]
    out = dict(reference_domain=[0., 1.], oracle=refs,
               cases=CASES, weights=WEIGHTS, steps=STEPS,
               rows=len(rows), reviewer=reviewer, convergence=agg)
    Path('oq16_oracle_summary.json').write_text(json.dumps(out, indent=2))
    with open('oq16_oracle_rows.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('REVIEWER CASE:', json.dumps(reviewer))
    print('CONVERGENCE:', json.dumps(agg))
    print('COMPLETE', len(rows), 'method evaluations', flush=True)


if __name__ == '__main__':
    main()
