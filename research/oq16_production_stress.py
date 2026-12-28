"""Research only: reduced real model configurations and scaled exposure.
Use the original case_lisa hazard, XML vulnerability functions and mapping
weights. Only select rows/models and replicate exposure with unique IDs.
No monkeypatch changes model evaluation; trace and time the actual calculator.
"""
import csv
import json
import os
import resource
import shutil
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import numpy as np
import scipy
from openquake.calculators.tests import CalculatorTestCase
from openquake.commonlib import datastore
from openquake.qa_tests_data.classical_risk import case_lisa
from openquake.risklib import scientific

ROOT = Path(case_lisa.__file__).parent
OUT = Path.cwd() / "oq16-stress-results"
OUT.mkdir(exist_ok=True)
NS = "http://openquake.org/xmlns/nrml/0.5"
ET.register_namespace("", NS)
ET.register_namespace("gml", "http://www.opengis.net/gml")
GROUPS = {"beta": {"MUR/LWAL+DNO/H2-C"},
          "perf": {"MUR/LWAL+DNO/H1-C", "MUR/LWAL+DNO/H1-R"}}


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, allow_nan=False))


def scalar(x):
    x = float(x)
    return x if np.isfinite(x) else None


def prepare_inputs(mode, n):
    target = OUT / f"input-{mode}-{n}"
    if (target / "job_risk.ini").exists():
        return target
    target.mkdir(exist_ok=True)
    with (ROOT / "taxonomy_mapping.csv").open() as f:
        reader = csv.DictReader(f)
        mapping = [r for r in reader if r["taxonomy"] in GROUPS[mode]]
        fields = reader.fieldnames
    with (target / "taxonomy_mapping.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(mapping)
    models = {r["conversion"] for r in mapping}
    tree = ET.parse(ROOT / "vulnerability_structural.xml")
    vm = tree.find(f"{{{NS}}}vulnerabilityModel")
    for vf in list(vm):
        if vf.tag == f"{{{NS}}}vulnerabilityFunction" and vf.attrib["id"] not in models:
            vm.remove(vf)
    tree.write(target / "vulnerability_structural.xml",
               encoding="utf-8", xml_declaration=True)
    shutil.copyfile(ROOT / "Exp_Schools_RNM.xml", target / "Exp_Schools_RNM.xml")
    with (ROOT / "Exp_Schools_RNM.csv").open() as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if r["TAXONOMY"] in GROUPS[mode]]
        fields = reader.fieldnames
    with (target / "Exp_Schools_RNM.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        if mode == "beta":
            assert len(rows) == n == 2
            w.writerows(rows)
        else:
            for i in range(n):
                r = rows[i % len(rows)].copy()
                r["ASSET_ID"] = f'{r["ASSET_ID"]}_{i}'
                w.writerow(r)
    shutil.copyfile(ROOT / "job_risk.ini", target / "job_risk.ini")
    return target


class ProductionStressTest(CalculatorTestCase):
    def test_hazard(self):
        self.run_calc(case_lisa.__file__, "job_haz.ini", concurrent_tasks="4")
        hid = self.calc.datastore.calc_id
        write_json("hazard.json", {"hazard_id": hid, "source": "case_lisa job_haz.ini"})
        print("HAZARD_ID", hid, flush=True)
        self.calc.datastore.close()

    def test_risk(self):
        mode = os.environ["OQ16_MODE"]
        variant = os.environ["OQ16_VARIANT"]
        n = int(os.environ["OQ16_N"])
        repeat = int(os.environ["OQ16_REPEAT"])
        target = prepare_inputs(mode, n)
        hid = json.loads((OUT / "hazard.json").read_text())["hazard_id"]
        result = dict(mode=mode, variant=variant, requested_assets=n,
                      repeat=repeat, hazard_id=hid, numpy=np.__version__,
                      scipy=scipy.__version__, phase_seconds={}, records=[])
        fname = f"{mode}-{variant}-{n}-{repeat}.json"
        original = scientific.classical

        def trace(vf, imls, poes, ratios, th, tr):
            out = original(vf, imls, poes, ratios, th, tr)
            bad = np.flatnonzero(~np.isfinite(out[1]))
            result["records"].append(dict(model=vf.id, points=len(ratios),
                unique_points=len(set(ratios)), contains_1e8=bool(
                    any(np.isclose(r, 1e-8, rtol=1e-6, atol=0.) for r in ratios)),
                bad_count=int(len(bad)), bad_ratios=[scalar(out[0][i]) for i in bad]))
            return out

        def timed(phase, func):
            def run(*args, **kwargs):
                start = time.perf_counter()
                try:
                    return func(*args, **kwargs)
                finally:
                    result["phase_seconds"][phase] = time.perf_counter() - start
            return run

        start = time.perf_counter()
        cpu = time.process_time()
        ds = None
        try:
            calc = self.get_calc(str(target), "job_risk.ini",
                                 hazard_calculation_id=str(hid), concurrent_tasks="4")
            result["phase_seconds"]["get_calc"] = time.perf_counter() - start
            self.calc = calc
            with patch.object(scientific, "classical", trace), \
                 patch.object(calc, "pre_execute", timed("pre_execute", calc.pre_execute)), \
                 patch.object(calc, "execute", timed("execute", calc.execute)), \
                 patch.object(calc, "post_execute", timed("post_execute", calc.post_execute)):
                with calc._monitor:
                    calc.run(export_dir=str(target), exports="")
            result["risk_wall_seconds"] = time.perf_counter() - start
            result["risk_cpu_seconds"] = time.process_time() - cpu
            result["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
            calc.datastore.close()
            ds = datastore.read(calc.datastore.calc_id)
            result["calc_id"] = ds.calc_id
            result["actual_assets"] = len(calc.assetcol)
            result["raw_calls"] = len(result["records"])
            result["bad_raw_calls"] = sum(r["bad_count"] > 0 for r in result["records"])
            assert result["actual_assets"] == n, result["actual_assets"]
            assert result["raw_calls"] > 0
            result["datasets"] = {}
            for key in ("loss_curves-stats", "loss_curves-rlzs",
                        "avg_losses-stats/structural", "avg_losses-rlzs/structural"):
                if key not in ds:
                    continue
                dataset = ds[key]
                details = dict(shape=list(dataset.shape),
                    logical_bytes=int(dataset.size * dataset.dtype.itemsize),
                    stored_bytes=int(dataset.id.get_storage_size()),
                    affected_assets=0, bad_cells=0, finite_sum=0.0)
                for i in range(0, n, 1024):
                    x = dataset[i:i+1024]
                    if key.startswith("loss_curves"):
                        x = x["structural"]
                        valid = np.isfinite(x["losses"])
                        bad = valid & ~np.isfinite(x["poes"])
                        details["points"] = x["losses"].shape[-1]
                    else:
                        bad = ~np.isfinite(x)
                        details["finite_sum"] += float(np.nansum(
                            np.where(np.isfinite(x), x, 0.), dtype=np.float64))
                        if mode == "beta":
                            details.setdefault("values", []).extend(
                                [[scalar(y) for y in row] for row in x])
                    details["bad_cells"] += int(bad.sum())
                    details["affected_assets"] += int(
                        np.any(bad.reshape(len(x), -1), axis=1).sum())
                result["datasets"][key] = details
            assert "loss_curves-stats" in result["datasets"] and "avg_losses-stats/structural" in result["datasets"]
            if mode == "perf":
                assert all(d["bad_cells"] == 0 for d in result["datasets"].values()), "Nonfinite output in benchmark"
                if variant == "direct":
                    assert max(r["unique_points"] for r in result["records"]) > 52, "Union path not exercised"
            result["status"] = "completed"
        except Exception as e:
            result["status"] = "error"
            result["error"] = repr(e)
            result["traceback"] = traceback.format_exc()
            raise
        finally:
            if ds is not None:
                ds.close()
            result.setdefault("risk_wall_seconds", time.perf_counter() - start)
            result.setdefault("peak_rss_mib", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
            write_json(fname, result)
            print("STRESS_RESULT", json.dumps({k:v for k,v in result.items() if k not in ("records", "traceback")}), flush=True)
