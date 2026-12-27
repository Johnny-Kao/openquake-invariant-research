"""OQ58 P5/P6 local-block and phase attribution, native Engine.
Source statements selected from pinned commits, unchanged computation.
Timing and traced-memory diagnostics run separately; outputs compared exactly.
"""
import ast
import cProfile
import gc
import json
import random
import statistics
import subprocess
import time
import tracemalloc
import types

import numpy as np
import pandas as pd
import benchmark as b

BASE, CAND = b.BASE, b.CAND
refs = (BASE, CAND)
RNG = np.random.default_rng(58)

def node_for(ref, module, cls, name):
    rel = module.__name__.replace(".", "/") + ".py"
    raw = subprocess.check_output(["git", "show", f"{ref}:{rel}"], text=True)
    cls_node = next(x for x in ast.parse(raw).body
                    if isinstance(x, ast.ClassDef) and x.name == cls)
    return next(x for x in cls_node.body
                if isinstance(x, ast.FunctionDef) and x.name == name)

def match(body, prefix):
    found = [x for x in body if ast.unparse(x).startswith(prefix)]
    assert len(found) == 1, (prefix, len(found))
    return found[0]

def block(ref, label):
    module = b.mvn if label != "indices" else b.gmf
    if label == "mean":
        n = node_for(ref,module,"TruncatedMVN","sample")
        stmts = [match(n.body,"rv +=")]
        args, result = "self,rv", "rv"
    elif label == "scale":
        n = node_for(ref,module,"TruncatedMVN","compute_factors")
        stmts = [match(n.body,"scaled_L =")]
        args, result = "self,D", "scaled_L"
    elif label == "jacobian":
        n = node_for(ref,module,"TruncatedMVN","get_gradient_function")
        nested = match(n.body,"def gradpsi")
        stmts = [match(nested.body,"DL =")]
        args, result = "dP,L,d", "DL"
    else:
        n = node_for(ref,module,"GmfComputer","strip_zeros")
        stmts = match(n.body,"if event_indices is None:").orelse
        args, result = "self,event_indices", "eid_sid_rlz"
    expr = ast.parse("def run("+args+"):\n    pass")
    expr.body[0].body = stmts + [ast.parse("return "+result).body[0]]
    ns = dict(vars(module))
    exec(compile(ast.fix_missing_locations(expr), ref, "exec"),ns)
    return ns["run"]

def ratio(rows):
    return statistics.median(x["B"]/x["A"] for x in rows)

def micro(label, d, n):
    funcs = [block(ref,label) for ref in refs]
    if label == "mean":
        rv = np.zeros((d,n)); mu = RNG.normal(size=d)
        obj = types.SimpleNamespace(orig_mu=mu,dim=d)
        def prepare():
            rv.fill(0)
            return (obj,rv)
    elif label in ("scale","jacobian"):
        mat = RNG.normal(size=(d,d))
        vec = RNG.uniform(.5,2,size=d)
        obj = types.SimpleNamespace(unscaled_L=mat,dim=d)
        def prepare():
            return (obj,vec) if label=="scale" else (vec,mat,d)
    else:
        obj = types.SimpleNamespace(ctx=types.SimpleNamespace(sids=np.arange(d,dtype="u4")*2),
                 eid=np.arange(n,dtype="u4")+10,rlz=np.arange(n,dtype="u4")%3)
        indices=np.arange(n)[::-1]
        def prepare():
            return (obj,indices)
    x=funcs[0](*prepare()).copy()
    y=funcs[1](*prepare())
    exact=b.equality(x,y)
    del x,y
    rows=[]
    repeats=25 if label in ("scale","jacobian") and d<=128 else 3
    for i in range(15):
        order=[("A",0),("A2",0),("B",1)]
        random.Random(58+i).shuffle(order)
        row={}
        for key,j in order:
            ts=[]
            for _ in range(repeats):
                args=prepare()
                t=time.process_time_ns()
                out=funcs[j](*args)
                ts.append(time.process_time_ns()-t)
                del out
            row[key]=statistics.median(ts)
        rows.append(row)
    peaks={}
    for key,j in (("A",0),("B",1)):
        args=prepare()
        gc.collect()
        tracemalloc.start()
        out=funcs[j](*args)
        peaks[key]=tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        del out
    return {"shape":[d,n],"exact":exact,"median_cpu_ns":{k:statistics.median(r[k] for r in rows) for k in rows[0]},
            "paired_B_A":ratio(rows),"paired_A2_A":statistics.median(r["A2"]/r["A"] for r in rows),
            "peak_bytes":peaks,"raw":rows}

class Probe:
    def __init__(self,mode):
        self.mode=mode; self.rows={}; self.prev=None
    def mark(self,name):
        if self.mode=="cpu":
            now=time.process_time_ns()
            if self.prev is not None:
                self.rows[self.prev]=now-self.start
            self.start=now
        else:
            current,peak=tracemalloc.get_traced_memory()
            if self.prev is not None:
                self.rows[self.prev]={"entry_live":self.start,"exit_live":current,"absolute_peak":peak,
                                     "above_entry_peak":peak-self.start}
            tracemalloc.reset_peak()
            self.start=tracemalloc.get_traced_memory()[0]
        self.prev=name

def instrument_source(probe):
    original=b.source
    def source(ref,module,name,cls=None,globals_patch=None):
        if name not in ("TruncatedMVN","strip_zeros"):
            return original(ref,module,name,cls,globals_patch)
        rel=module.__name__.replace(".","/")+".py"
        raw=subprocess.check_output(["git","show",f"{ref}:{rel}"],text=True)
        tree=ast.parse(raw)
        if name=="TruncatedMVN":
            node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==name)
            meth=next(x for x in node.body if isinstance(x,ast.FunctionDef) and x.name=="sample")
            boundaries=[("if self.psistar is None:","factorization"),("rv = np.array","rejection_sampling"),
                        ("order =","matrix_and_reorder"),("rv +=","add_mean"),("return rv","end")]
        else:
            klass=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls)
            node=meth=next(x for x in klass.body if isinstance(x,ast.FunctionDef) and x.name==name)
            boundaries=[("if event_indices is None:","index_build"),("for key, val","concatenate"),
                        ("gmv =","mask_and_columns"),("df = pandas.DataFrame","dataframe"),
                        ("df['eid'] =","assign_indices"),("df = df[ok]","filter_rows"),
                        ("minimum =","secondary_filter"),("return df","end")]
        lookup={id(match(meth.body,p)):label for p,label in boundaries}
        new=[]
        for stmt in meth.body:
            if id(stmt) in lookup:
                new.append(ast.parse("_probe.mark("+repr(lookup[id(stmt)])+")").body[0])
            new.append(stmt)
        meth.body=new
        ns=dict(vars(module));ns["_probe"]=probe
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                     f"{ref}:{rel}","exec"),ns)
        return ns[name]
    return source

def phases(case):
    original=b.source
    normal=b.make(case)[:2]
    ref_outputs=[f() for f in normal]
    b.equality(*ref_outputs)
    result={}
    for mode in ("cpu","memory"):
        probes=[Probe(mode),Probe(mode)]
        fns=[]
        for j in range(2):
            b.source=instrument_source(probes[j])
            try:
                fns.append(b.make(case)[j])
            finally:
                b.source=original
        rows={"A":[],"B":[]}
        for i in range(9 if mode=="cpu" else 3):
            order=[0,1];random.Random(i+58).shuffle(order)
            for j in order:
                p=probes[j];p.rows={};p.prev=None
                gc.collect()
                if mode=="memory":
                    tracemalloc.start()
                out=fns[j]()
                if mode=="memory":
                    tracemalloc.stop()
                b.equality(ref_outputs[j],out)
                del out
                rows["AB"[j]].append(p.rows)
        result[mode]={"raw":rows}
        for key,values in rows.items():
            if mode=="cpu":
                result[mode][key]={phase:statistics.median(v[phase] for v in values) for phase in values[0]}
            else:
                result[mode][key]={phase:{metric:statistics.median(v[phase][metric] for v in values)
                    for metric in values[0][phase]} for phase in values[0]}
    # Separate cProfile of uninstrumented full methods, timing diagnostic only.
    result["profile"]={}
    for j,f in enumerate(normal):
        p=cProfile.Profile()
        p.enable()
        out=f()
        p.disable()
        b.equality(ref_outputs[j],out)
        result["profile"]["AB"[j]]=[{"name":str(x.code),"calls":x.callcount,"self_seconds":x.inlinetime,
          "cumulative_seconds":x.totaltime} for x in sorted(p.getstats(),key=lambda x:x.inlinetime,reverse=True)[:15]]
    return result

if __name__=="__main__":
    result={"numpy":np.__version__,"micro":{},"phases":{}}
    path=b.HERE/"p56-results.json"
    for label,shapes in (("mean",[(3,9),(12,10000),(12,100000),(64,100000)]),
                         ("scale",[(3,3),(12,12),(128,128),(512,512)]),
                         ("jacobian",[(3,3),(12,12),(128,128),(512,512)]),
                         ("indices",[(1,1),(500,1000),(1000,4000),(10000,1000)])):
        for d,n in shapes:
            key=f"{label}:{d}x{n}"
            record=micro(label,d,n)
            result["micro"][key]=record
            print("MICRO",key,json.dumps({k:v for k,v in record.items() if k!="raw"}),flush=True)
            path.write_text(json.dumps(result,indent=2))
    for case in ("truncated_mvn:large","gmf_index:large"):
        record=phases(case)
        result["phases"][case]=record
        print("PHASES",case,json.dumps({k:{x:y for x,y in v.items() if x!="raw"} for k,v in record.items()}),flush=True)
        path.write_text(json.dumps(result,indent=2))
        record=b.measure(case)
        result.setdefault("full_uninstrumented",{})[case]=record
        print("FULL",case,json.dumps({k:v for k,v in record.items() if k!="samples"}),flush=True)
        path.write_text(json.dumps(result,indent=2))
