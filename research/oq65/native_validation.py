"""OQ-65 native differential and paired allocation/timing evidence."""
import json
import os
import pathlib
import platform
import sys
import time
import tracemalloc
from statistics import median
from types import ModuleType

import numpy as np
import scipy
from openquake.hazardlib.geo import mesh_utils as new

old = ModuleType("oq65_baseline_mesh_utils")
baseline = pathlib.Path(sys.argv[1])
exec(compile(baseline.read_text(), str(baseline), "exec"), old.__dict__)
assert pathlib.Path(new.__file__).resolve().is_relative_to(pathlib.Path.cwd())
assert "openquake/hazardlib/geo/mesh_utils.py" in str(new.__file__)
rng = np.random.default_rng(65)
names = ["min_cartesian_distances", "closest_point_indices"]
checks = 0
for shape in [(0,0),(0,1),(1,0),(1,1),(2,5),(7,31),(1025,1025),
              (1,20001),(100,10001),(1024,1025),(2049,513)]:
    for d in (1, 3):
        for dtype in (np.float32, np.float64):
            source = rng.normal(size=(shape[0], d)).astype(dtype)
            target = rng.normal(size=(shape[1], d)).astype(dtype)
            if len(source) > 1 and len(target):
                source[-1] = source[0]
                target[-1] = source[0]
            for a,b in [(source,target),(source[::-1],target[::-1])]:
                before_a, before_b = a.copy(), b.copy()
                for name in names:
                    try:
                        ref = getattr(old,name)(a,b)
                    except ValueError:
                        try:
                            getattr(new,name)(a,b)
                        except ValueError:
                            checks += 1
                            continue
                        raise AssertionError((name,shape,"expected ValueError"))
                    result = getattr(new,name)(a,b)
                    np.testing.assert_array_equal(ref,result)
                    assert (ref.shape,ref.dtype,ref.strides,ref.flags.owndata) == (
                        result.shape,result.dtype,result.strides,result.flags.owndata)
                    assert ref.tobytes() == result.tobytes()
                    checks += 1
                np.testing.assert_array_equal(before_a,a)
                np.testing.assert_array_equal(before_b,b)
# Verify the actual distance matrix shapes, not just intended block-size math.
bounds = []
for shape in [(3000,3000),(12000,1000),(1,20001),(1024,1025)]:
    s,t = rng.normal(size=(shape[0],3)),rng.normal(size=(shape[1],3))
    for name in names:
        entry = {"shape":shape,"function":name}
        for tag,mod in [("baseline",old),("candidate",new)]:
            calls = []
            original = mod.cdist
            def spy(a,b,*args,**kwargs):
                calls.append((len(a),len(b)))
                return original(a,b,*args,**kwargs)
            mod.cdist = spy
            try:
                getattr(mod,name)(s,t)
            finally:
                mod.cdist = original
            entry[tag]={"calls":len(calls),"max_elements":max(a*b for a,b in calls),
                        "max_targets":max(b for a,b in calls)}
        assert entry["candidate"]["max_elements"] <= max(2**20,shape[0])
        assert entry["candidate"]["max_targets"] <= 10000
        if shape == (3000,3000):
            assert entry["baseline"]["max_elements"] == 9000000
            assert entry["candidate"]["max_elements"] < entry["baseline"]["max_elements"]
        bounds.append(entry)
print("Native exact differential checks:",checks, "matrix guards:",len(bounds),flush=True)
results = []
for shape in [(1,1),(10,10),(1,20001),(100,10000),(3000,3000),(12000,1000),(1000,12000)]:
    source,target=rng.normal(size=(shape[0],3)),rng.normal(size=(shape[1],3))
    for name in names:
        funcs = {"baseline":getattr(old,name),"candidate":getattr(new,name)}
        for f in funcs.values():
            f(source,target)
        # Interleave both functions in balanced orders, small calls batched.
        n = 1000 if shape[0]*shape[1] < 1000 else 1
        raw={"baseline":[],"candidate":[]}
        for i in range(7):
            for tag in (("baseline","candidate") if i%2==0 else ("candidate","baseline")):
                f=funcs[tag]
                wall,cpu=time.perf_counter_ns(),time.process_time_ns()
                for _ in range(n):
                    f(source,target)
                raw[tag].append({"wall_ns":(time.perf_counter_ns()-wall)/n,
                                 "cpu_ns":(time.process_time_ns()-cpu)/n})
        peaks={}
        for tag,f in funcs.items():
            tracemalloc.start()
            result=f(source,target)
            _,peak=tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peaks[tag]=peak
            del result
        summary={tag:{"wall_ms":median(x["wall_ns"] for x in samples)/1e6,
                      "cpu_ms":median(x["cpu_ns"] for x in samples)/1e6,
                      "peak_bytes":peaks[tag]} for tag,samples in raw.items()}
        results.append({"shape":shape,"function":name,"samples":raw,"summary":summary})
        print(shape,name,summary,flush=True)
out={"python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,
     "platform":platform.platform(),"upstream_sha":os.environ.get("UPSTREAM_SHA"),
     "checks":checks,"bounds":bounds,"results":results}
pathlib.Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
