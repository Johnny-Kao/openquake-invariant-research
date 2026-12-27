import pathlib,ast,time,statistics,tracemalloc,json,random
import numpy as np,pandas as pd
from unittest import mock
from openquake.risklib import scientific as sci
out=pathlib.Path(__file__).parent
source=(out/'base/openquake/risklib/scientific.py').read_text();node=next(x for x in ast.parse(source).body if getattr(x,'name',None)=='losses_by_period');ns=dict(sci.__dict__);exec(compile(ast.Module(body=[node],type_ignores=[]),'baseline','exec'),ns);a=ns['losses_by_period']
node=next(x for x in ast.parse(pathlib.Path(sci.__file__).read_text()).body if getattr(x,'name',None)=='losses_by_period'); ns2=dict(sci.__dict__);exec(compile(ast.Module(body=[node],type_ignores=[]),'candidate','exec'),ns2);b=ns2['losses_by_period']
rng=np.random.default_rng(55)
def check(x,y):
 assert x.keys()==y.keys()
 for k in x:
  assert x[k].dtype==y[k].dtype and x[k].shape==y[k].shape and x[k].tobytes()==y[k].tobytes(),(k,x[k],y[k])
checks=0
for k in [1,2,8,127]:
 for n in [k,k+1,k+2,k+1000]:
  for sort in [False,True]:
   for dt in ['f4','f8']:
    for et in [1.,100.,1234.5]:
     for arr in [rng.uniform(-10,100,k).astype(dt),np.zeros(k,dt),rng.uniform(0,100,k).astype(dt)]:
      rp=np.unique(np.r_[np.geomspace(.0001,et*2,30),et/np.arange(n,0.,-1)])
      for vals in [arr,arr.tolist(),pd.Series(arr)]:
       check(a(vals,rp,n,et,sort),b(vals,rp,n,et,sort));checks+=1
# Empty input is rejected by the existing API; compare exceptions.
for fn in (a, b):
 try: fn(np.array([],dtype='f4'),[1,100],100,100.)
 except AssertionError: pass
 else: raise AssertionError('empty input contract changed')
for et in [0.,-1.,np.inf,np.nan]:
 with np.errstate(all='ignore'):
  try:x=a([1.,2.],[1,2,3],10,et)
  except Exception as e:
   try:b([1.,2.],[1,2,3],10,et)
   except Exception as f:assert type(e)==type(f) and str(e)==str(f)
   else:raise AssertionError('error lost')
  else:check(x,b([1.,2.],[1,2,3],10,et))
for n in [0,1]:
 try:a([1.,2.],[1,2,3],n,10.)
 except ValueError as e:
  try:b([1.,2.],[1,2,3],n,10.)
  except ValueError as f:assert str(e)==str(f)
  else:raise AssertionError('error lost')
for factor in [lambda x:1+np.log(x),lambda x:np.ones_like(x)]:
 check(a([1.,2.,3.],[1,2,3],100,100.,pla_factor=factor),b([1.,2.,3.],[1,2,3],100,100.,pla_factor=factor))
# A/A/B paired blocks, CPU time; separate allocation tracing.
def bench(f,g,n=9):
 funcs=[f,f,g];samples=[[],[],[]];p=random.Random(55)
 for fn in funcs:fn()
 for _ in range(n):
  order=list(range(3));p.shuffle(order)
  for i in order:
   t=time.process_time();funcs[i]();samples[i].append((time.process_time()-t)*1000)
 peaks=[]
 for fn in [f,g]:
  tracemalloc.start();fn();peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
 return dict(cpu_ms=[statistics.median(x) for x in samples],paired_B_A=statistics.median(y/x for x,y in zip(samples[0],samples[2])),paired_A_A=statistics.median(y/x for x,y in zip(samples[0],samples[1])),raw=samples,peak_bytes=peaks)
rows=[]
for n,k in [(100000,100000),(1000000,1000000),(1000000,100),(5000000,1000)]:
 args=(rng.uniform(0,100,k).astype('f4'),np.geomspace(1,20000,100),n,20000.);check(a(*args),b(*args));rows.append(dict(events=n,losses=k,**bench(lambda:a(*args),lambda:b(*args))))
# Real Risklib consumer, sparse EP/AEP/OEP workload.
builder=sci.LossCurvesMapsBuilder([],np.arange(1,101),None,[1.],20000.,1.)
groups=[(rng.integers(0,10000,300),rng.uniform(0,100,300).astype('f4')) for _ in range(40)]
def run(fn):
 with mock.patch.object(sci,'losses_by_period',fn):return [builder.build_curve(y,'loss',v,'ep, aep, oep','structural',1000000) for y,v in groups]
for x,y in zip(run(a),run(b)):check(x,y)
result=dict(differential=checks,bench=rows,builder=bench(lambda:run(a),lambda:run(b),5),scope='native Risklib with synthetic inputs, exact baseline and candidate functions compiled identically')
(out/'OQ32-final-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,default=str),flush=True)

