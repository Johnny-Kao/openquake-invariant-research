"""OQ-58 paired measurements of exact native method bodies, not whole Engine."""
import ast
import gc
import json
import os
import pathlib
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
import types

import numpy as np
import pandas as pd
from openquake.baselib.general import DictArray
from openquake.hazardlib import truncated_mvn as mvn
from openquake.hazardlib.calc import conditioned_gmfs as cg, gmf
from openquake.hazardlib.gsim import bayless_abrahamson_2018 as ba
from openquake.hazardlib.gsim import aristeidou_2024 as ar
from openquake.hazardlib.imt import from_string
from openquake.risklib import riskmodels as rm, scientific

ROOT = pathlib.Path.cwd()
HERE = pathlib.Path(__file__).resolve().parent
BASE = "5018d70b86ed0d2fa13dbd6597e0a39d786de89a"
CAND = "5e7187234999a6975b666a743edb3a43b1f035ae"
DATA = ROOT / "openquake/hazardlib/tests/gsim/data"


def source(ref, module, name, cls=None, globals_patch=None):
    rel = module.__name__.replace(".", "/") + ".py"
    raw = subprocess.check_output(["git", "show", f"{ref}:{rel}"], text=True)
    body = ast.parse(raw).body
    if cls:
        body = next(x.body for x in body if isinstance(x, ast.ClassDef)
                    and x.name == cls)
    node = next(x for x in body if isinstance(x, (ast.ClassDef, ast.FunctionDef))
                and x.name == name)
    ns = dict(vars(module))
    ns.update(globals_patch or {})
    exec(compile(ast.Module(body=[node], type_ignores=[]),
                 f"{ref}:{rel}", "exec"), ns)
    return ns[name]


def fixture(path, n):
    df = pd.read_csv(path)
    pars = [c for c in df if c.startswith(("rup_", "dist_", "site_"))]
    cols = [c for c in df if c not in pars + ["result_type", "damping"]]
    imts = [from_string(c.upper() if not c.startswith(
        ("Sa_avg", "AvgSA", "SDi")) else c) for c in cols[:7]]
    ctx = np.rec.fromarrays([np.resize(df[c].to_numpy(dtype=np.float64), n)
                            for c in pars],
                           names=[c.split("_", 1)[1] for c in pars])
    return ctx, imts


# Each case builds identical input before measurement. Returned outputs are
# intentionally included in tracemalloc; fixtures/preallocated inputs excluded.
def make(case):
    label, size = case.split(":")
    large = size == "large"
    RNG = np.random.default_rng(sum(map(ord, case)) + 58)
    if label == "classical_risk":
        n = 10000 if large else 1
        vf = scientific.VulnerabilityFunction(
            "VF", "PGA", [.1,.2,.4,.6], [.05,.08,.2,.4],
            [.5,.3,.2,.1], "LN")
        vf.init()
        ratios = tuple(vf.mean_loss_ratios_with_steps(2))
        model = types.SimpleNamespace(
            risk_functions={"groundshaking":{"structural":vf}},
            loss_ratios={"structural":ratios},
            hazard_imtls=DictArray({"PGA":np.array([.01,.08,.17,.26,.36,.55,.7])}),
            risk_investigation_time=1, investigation_time=50)
        assets = pd.DataFrame({"value-structural":RNG.random(n)*1000})
        hazard = np.array([.99,.96,.89,.82,.7,.4,.01])
        def factory(ref):
            fn = source(ref, rm, "classical_risk", "RiskModel")
            return lambda: fn(model, "groundshaking", "structural", assets, hazard)
        shape = {"assets":n,"ratios":len(ratios)}
    elif label == "truncated_mvn":
        d, n = (12, 10000) if large else (3, 9)
        x = RNG.normal(size=(d,d))
        cov = x@x.T + np.eye(d)*2
        mu = RNG.normal(size=d)
        # IID-ish broad symmetric bounds preserve a manageable rejection rate.
        lb, ub = mu - 3*np.sqrt(np.diag(cov)), mu + 3*np.sqrt(np.diag(cov))
        def factory(ref):
            cls = source(ref, mvn, "TruncatedMVN")
            return lambda: cls(mu.copy(),cov.copy(),lb.copy(),ub.copy(),58).sample(n)
        shape = {"dimensions":d,"samples":n,"includes_factorization":True}
    elif label in ("bayless","aristeidou"):
        n = 1000 if large else 2
        if label == "bayless":
            model = ba.BaylessAbrahamson2018()
            ctx, imts = fixture(DATA/"BA18/BA18_mean_reduced.csv", n)
            def factory(ref):
                helper = source(ref,ba,"_get_nl_site_response")
                fn = source(ref,ba,"compute","BaylessAbrahamson2018",
                            {"_get_nl_site_response":helper})
                def call():
                    out = np.zeros((4,len(imts),len(ctx)))
                    fn(model,ctx,imts,*out)
                    return out
                return call
        else:
            model = ar.AristeidouEtAl2024()
            ctx, imts = fixture(DATA/"ASO24/ASO24_ROTD50_MEAN.csv", n)
            def factory(ref):
                fn = source(ref,ar,"compute","AristeidouEtAl2024")
                def call():
                    out = np.zeros((4,len(imts),len(ctx)))
                    fn(model,ctx,imts,*out)
                    return out
                return call
        shape = {"sites":n,"imts":len(imts),"fixture_rows_repeated":True}
    elif label == "conditioned_mean":
        m,n,e = (3,1000,1000) if large else (1,1,1)
        vals=RNG.normal(size=(m,n,1))
        cond=types.SimpleNamespace(g=4,inp=types.SimpleNamespace(imts_Y=range(m)),
            get_mu_tau_phi=lambda k,*args:(vals[k],None,None,""))
        computer=types.SimpleNamespace(E=e,M=m,N=n,tlw=0.,tlb=0.,
            cmaker=types.SimpleNamespace(gsims=[1]))
        # Explicit controlled non-joint branch, identical to native differential.
        def factory(ref):
            fn=source(ref,cg,"conditioned",globals_patch={"use_joint_conditioning":lambda c:False})
            return lambda: fn(computer,cond,None)[4]
        shape={"imts":m,"sites":n,"events":e,"zero_truncation":True}
    elif label == "gmf_index":
        n,e,m=(500,1000,2) if large else (1,1,1)
        sites=np.arange(n,dtype="uint32")*2
        events=np.arange(e,dtype="uint32")+10
        rlz=np.arange(e,dtype="uint32")%3
        indices=np.arange(e)[::-1]
        obj=types.SimpleNamespace(ctx=types.SimpleNamespace(sids=sites),
            eid=events,rlz=rlz,rlzs=np.arange(3,dtype="uint32"),
            gmv_fields=["gmv_"+str(i) for i in range(m)],
            cmaker=types.SimpleNamespace(oq=types.SimpleNamespace(minimum_intensity={},sec_imts=[])))
        vals=RNG.random((n,m,e)).astype("f4")
        if large:
            vals[::2,:,::2]=0
        else:
            vals.fill(.5)
        def factory(ref):
            fn=source(ref,gmf,"strip_zeros","GmfComputer")
            return lambda: fn(obj,{"gmv":[vals]},indices)
        shape={"sites":n,"events":e,"imts":m,"explicit_indices":True}
    else:
        raise ValueError(case)
    return factory(BASE),factory(CAND),shape


def equality(x,y):
    if isinstance(x,pd.DataFrame):
        pd.testing.assert_frame_equal(x,y,check_exact=True)
        return len(x)
    assert x.shape==y.shape and x.dtype==y.dtype
    assert x.tobytes()==y.tobytes()
    return int(x.size)


def hwm():
    return int(next(x.split()[1] for x in pathlib.Path("/proc/self/status")
                    .read_text().splitlines() if x.startswith("VmHWM:")))


def worker(case, variant):
    a,b,shape = make(case)
    fn = a if variant=="A" else b
    gc.collect()
    before=hwm()
    out=fn()
    print(json.dumps({"before_kib":before,"peak_kib":hwm(),
                      "output_size":len(out)}))


def measure(case):
    a,b,shape=make(case)
    x,y=a(),b()
    count=equality(x,y)
    del x,y
    repeats=3 if case.endswith(":small") else 1
    samples=[]
    for i in range(9):
        order=[("A",a),("A2",a),("B",b)]
        random.Random(580+i).shuffle(order)
        row={}
        for key,fn in order:
            gc.collect()
            cpu,wall=time.process_time_ns(),time.perf_counter_ns()
            for _ in range(repeats):
                result=fn()
                del result
            row[key]=[(time.process_time_ns()-cpu)/1e6/repeats,
                      (time.perf_counter_ns()-wall)/1e6/repeats]
        samples.append(row)
    peak={}
    for key,fn in (("A",a),("B",b)):
        gc.collect()
        tracemalloc.start()
        result=fn()
        peak[key]=tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        del result
    med={k:[statistics.median(row[k][i] for row in samples)
            for i in (0,1)] for k in ("A","A2","B")}
    data={"shape":shape,"exact_output_count":count,"repeats":repeats,
          "samples":samples,"median_cpu_wall_ms":med,
          "peak_traced_bytes":peak,
          "paired_cpu_B_A":statistics.median(s["B"][0]/s["A"][0] for s in samples),
          "paired_cpu_A2_A":statistics.median(s["A2"][0]/s["A"][0] for s in samples)}
    if case.endswith(":large"):
        data["fresh_process_hwm"]={}
        for key in ("A","B"):
            raw=subprocess.check_output([sys.executable,__file__,"--worker",case,key],text=True)
            data["fresh_process_hwm"][key]=json.loads(raw.splitlines()[-1])
    return data


if __name__=="__main__":
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    if len(sys.argv)>1:
        worker(sys.argv[2],sys.argv[3])
    else:
        out={"environment":{"python":sys.version,"numpy":np.__version__,
            "cpu_affinity":list(os.sched_getaffinity(0)),
            "loadavg":os.getloadavg(),
            "memory_limit":pathlib.Path("/sys/fs/cgroup/memory.max").read_text().strip() if pathlib.Path("/sys/fs/cgroup/memory.max").exists() else "unavailable",
            "cpu_limit":pathlib.Path("/sys/fs/cgroup/cpu.max").read_text().strip() if pathlib.Path("/sys/fs/cgroup/cpu.max").exists() else "unavailable"},"cases":{}}
        for label in ("classical_risk","truncated_mvn","bayless","conditioned_mean","aristeidou","gmf_index"):
            for size in ("small","large"):
                case=label+":"+size
                data=measure(case)
                out["cases"][case]=data
                print(case,json.dumps({k:v for k,v in data.items() if k!="samples"}),flush=True)
                (HERE/"results.json").write_text(json.dumps(out,indent=2))
        print("BENCHMARK RESULTS",flush=True)
        print(json.dumps(out,indent=2),flush=True)
