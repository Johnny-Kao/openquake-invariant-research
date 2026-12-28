"""OQ-66A native validation: exact baseline function vs patched native module.
Actual imported consumer methods are called with controlled inputs; full calculator QA separately.
"""
import ast, doctest, gc, json, os, pathlib, sys, time, tracemalloc, types, warnings
from collections import Counter
import numpy as np
import scipy
from openquake.baselib import general
from openquake.calculators.event_based_risk import fast_agg as consumer
from openquake.risklib.asset import AssetCollection
D=pathlib.Path(__file__).parent
S=pathlib.Path(general.__file__).parents[1]
rng=np.random.default_rng(6566)
oldagg=pathlib.Path(sys.argv[1]).read_text()
candidate_src=pathlib.Path(general.__file__).read_text()
assert pathlib.Path(general.__file__).resolve().is_relative_to(pathlib.Path.cwd())
agg_old='    return uniq, fast_agg(indices, values, axis)'
agg_new="""    # The inverse indices of a nonempty 1D unique result are dense.
    M = len(uniq) if indices.ndim == 1 and len(uniq) else None
    return uniq, fast_agg(indices, values, axis, M=M)"""
assert oldagg.count(agg_old)==1, 'Expected unmodified source'
newagg=oldagg.replace(agg_old,agg_new)
def extracted(src,name,env):
    node=next(n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns=dict(env);exec(compile(ast.Module(body=[node],type_ignores=[]),name,'exec'),ns);return ns[name]
assert newagg == candidate_src, 'Patch differs from expected exact baseline replacement'
old_agg=extracted(oldagg,'fast_agg2',vars(general))
new_agg=general.fast_agg2
checks=Counter()
def eq(a,b):
    if isinstance(a,tuple):
        assert isinstance(b,tuple) and len(a)==len(b)
        for x,y in zip(a,b):eq(x,y)
        return
    assert type(a)==type(b),(type(a),type(b))
    if isinstance(a,np.ndarray):
        assert a.shape==b.shape and a.dtype==b.dtype and a.flags.writeable==b.flags.writeable
        if a.dtype.hasobject: np.testing.assert_array_equal(a,b)
        else: assert a.tobytes()==b.tobytes(),(a,b)
    else:assert a==b

def compare(f,g,args,label):
    def run(fn):
        try:return ('ok',fn(*args))
        except Exception as e:return ('err',type(e).__name__,str(e))
    with warnings.catch_warnings(record=True) as w1:
        warnings.simplefilter('always');a=run(f)
    with warnings.catch_warnings(record=True) as w2:
        warnings.simplefilter('always');b=run(g)
    assert [(w.category,str(w.message)) for w in w1]==[(w.category,str(w.message)) for w in w2],label
    assert a[0]==b[0],(label,a,b)
    if a[0]=='ok':eq(a[1],b[1])
    else:assert a==b,(label,a,b)
    checks[label]+=1
    return a
for n in [0,1,2,7,33,100]:
    for tags in [rng.integers(0,7,n,dtype='u8'),rng.integers(-3,4,n),rng.integers(0,7,n).astype('U3'),rng.integers(0,7,n).astype('S3'),np.resize(np.array([0.,np.nan,np.inf,-0.,-np.inf]),n),np.resize(np.array([1+2j,2+1j,complex(np.nan,0)]),n),np.resize(np.array(['a','b',None],object),n),np.array(list(zip(rng.integers(0,4,n),rng.integers(0,3,n))),dtype=[('tax','i4'),('region','i4')]),rng.integers(0,2,n).astype(bool),rng.integers(0,7,n).tolist()]:
        for values in [None,rng.normal(size=n).astype('f4'),rng.normal(size=n),rng.integers(-2,3,n),rng.normal(size=(n,3)).astype('f4'),rng.normal(size=(n,2,2)),np.empty((n,0)),np.zeros(n+1)]:
            for axis in [0,1,-1] if values is not None and values.ndim>1 else [0]:compare(old_agg,new_agg,(tags,values,axis),'agg')
for shape in [(2,2),(2,1),(1,2),(0,2),(2,0),(),(1,1,1),(3,2,2)]:
    tags=rng.integers(0,4,size=shape)
    for values in [None,np.arange(tags.size,dtype='f4'),np.ones((tags.size,2))]:compare(old_agg,new_agg,(tags,values),'agg_multidim')
for fn,label in [(old_agg,'old'),(new_agg,'new')]:
    tst=doctest.DocTestParser().get_doctest(fn.__doc__,dict(vars(general),fast_agg2=fn),'fast_agg2','general.py',0)
    res=doctest.DocTestRunner().run(tst);assert res.failed==0;checks['native_agg_'+label]=res.attempted

from collections import defaultdict
# Original event-risk consumer, unchanged source.
assert consumer.__module__ == 'openquake.calculators.event_based_risk'
for n in [1,10,100,1000,10000]:
    for d in [1,2,4]:
        keys=rng.integers(0,max(1,n//3),n,dtype='u8')+np.uint64(2**32)
        v=rng.random((n,d)).astype('f4')
        def run(fn):
            general.fast_agg2=fn
            try:
                out=defaultdict(lambda:np.zeros((3,d),np.float64))
                for li in [2,0,1,2]:consumer(keys,v,li,out)
                return out
            finally:general.fast_agg2=new_agg
        a,b=run(old_agg),run(new_agg);assert list(a)==list(b)
        for k in a:eq(a[k],b[k])
        checks['event_risk_consumer']+=1
# Original asset aggregation method, real method with minimal input object.
class Assets:
    aggregateby=AssetCollection.aggregateby
    def __len__(self):return len(self.array)
for n in [1,20,1000,10000]:
    a=Assets();a.array=np.zeros(n,dtype=[('taxonomy','u2'),('region','u2')]);a.array['taxonomy']=rng.integers(1,4,n);a.array['region']=rng.integers(1,5,n);a.tagcol=types.SimpleNamespace(tagnames=['taxonomy','region'],taxonomy=list(range(4)),region=list(range(5)))
    for shape in [(n,),(n,2),(n,2,3)]:
        v=rng.random(shape).astype('f4')
        def run(fn):
            general.fast_agg2=fn
            try:return a.aggregateby(['taxonomy','region'],v)
            finally:general.fast_agg2=new_agg
        eq(run(old_agg),run(new_agg));checks['asset_consumer']+=1
# Negative example: naive unconditional M changes a historical multi-dim error.
naive=extracted(oldagg.replace(agg_old,'    return uniq, fast_agg(indices, values, axis, M=len(uniq) or None)'),'fast_agg2',vars(general))
examples=[]
for shape in [(2,2),(2,1),(1,2),(2,0),(1,1,1)]:
    tags=np.arange(np.prod(shape)).reshape(shape)
    for v in [None,np.ones(shape[0]),np.ones((shape[0],2))]:
        def status(fn):
            try:r=fn(tags,v);return ('ok',repr(r))
            except Exception as e:return(type(e).__name__,str(e))
        a,b=status(old_agg),status(naive)
        if a!=b:examples.append({'shape':shape,'old':a,'unguarded':b})
def bench(f,g,reps=7,loops=1):
    f();g();out={k:{'cpu':[],'wall':[]} for k in ['old','new']}
    for i in range(reps):
        for k,fn in ([('old',f),('new',g)] if i%2==0 else [('new',g),('old',f)]):
            st=time.process_time_ns();w=time.perf_counter_ns()
            for _ in range(loops):v=fn();del v
            out[k]['cpu'].append((time.process_time_ns()-st)/loops/1e6);out[k]['wall'].append((time.perf_counter_ns()-w)/loops/1e6)
    for k,fn in [('old',f),('new',g)]:
        gc.collect();tracemalloc.start();v=fn();out[k]['peak']=tracemalloc.get_traced_memory()[1];tracemalloc.stop();del v
    return out

# Verify actual fast_agg M forwarding on normal and historical exceptional paths.
original_fast_agg=general.fast_agg
calls=[]
def observe(indices,values=None,axis=0,factor=None,M=None):
    calls.append((indices.ndim, M))
    return original_fast_agg(indices,values,axis,factor,M)
general.fast_agg=observe
try:
    new_agg(np.array(['A','B','A']))
    for t in (np.empty(0,dtype='i8'), np.array([[0,1],[1,0]])):
        try: new_agg(t)
        except (ValueError,TypeError): pass
finally:
    general.fast_agg=original_fast_agg
assert calls == [(1,2),(1,None),(2,None)],calls
checks['M_forwarding']=len(calls)
results={}
for n,k,d in [(100000,1000,2),(1000000,1000,2),(1000000,1000,4),(1000000,1000000,2)]:
    tags=rng.integers(0,k,n,dtype='u8');v=rng.normal(size=(n,d)).astype('f4')
    results[f'agg_{n}_{k}_{d}']=bench(lambda:old_agg(tags,v),lambda:new_agg(tags,v),reps=11)
for n,k,d,loops in [(1,1,2,1000),(10,3,2,1000),(1000,100,2,100)]:
    tags=rng.integers(0,k,n,dtype='u8');v=rng.normal(size=(n,d)).astype('f4')
    results[f'agg_{n}_{k}_{d}']=bench(lambda:old_agg(tags,v),lambda:new_agg(tags,v),reps=11,loops=loops)
tags=rng.integers(0,1000,100000,dtype='u8');v=rng.normal(size=(100000,2)).astype('f4')
results['control_agg']=bench(lambda:old_agg(tags,v),lambda:old_agg(tags,v),reps=15,loops=4)
record={'checks':dict(checks),'naive_counterexamples':examples,'results':results,'python':sys.version,'numpy':np.__version__,'affinity':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None}
record['scipy']=scipy.__version__
record['upstream_sha']=os.environ.get('UPSTREAM_SHA')
pathlib.Path(sys.argv[2]).write_text(json.dumps(record,indent=2))
print('Checks:',dict(checks),'naive counterexamples:',len(examples))
for k,v in results.items():print(k,[(q,round(float(np.median(v[q]['cpu'])),4),round(v[q]['peak']/2**20,4)) for q in ('old','new')])
