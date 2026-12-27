"""Native component differential; controlled fixtures for the affected methods."""
import sys, types, pathlib, unittest, json, hashlib
from unittest import mock
root=pathlib.Path(sys.argv[1]); destination=pathlib.Path(sys.argv[2]);sys.path.insert(0,str(root))
import numpy as np, pandas as pd
from openquake.hazardlib.gsim.bayless_abrahamson_2018 import BaylessAbrahamson2018
from openquake.hazardlib.gsim.aristeidou_2024 import AristeidouEtAl2024, AristeidouEtAl2024Geomean, AristeidouEtAl2024RotD100
from openquake.hazardlib.imt import from_string, EAS
from openquake.risklib import scientific
from openquake.baselib.general import DictArray
from openquake.hazardlib.truncated_mvn import TruncatedMVN
from openquake.risklib.tests import classical_test
result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(classical_test)); assert result.wasSuccessful()
summary={'native_classical_tests':result.testsRun,'cases':{},'references':{}}
output={}
def save(k,a):
 a=np.asarray(a); assert not np.any(np.isnan(a)) if a.dtype.fields is None else True
 output[k]=a.copy(); summary['cases'][k]={'shape':a.shape,'dtype':str(a.dtype),'sha256':hashlib.sha256(a.tobytes()).hexdigest()}

# A: actual method and rescale, actual scientific module and vulnerability function.
from openquake.risklib.riskmodels import RiskModel
rng=np.random.default_rng(58)
himls=np.array([.01,.08,.17,.26,.36,.55,.7]);hcurve=np.array([.99,.96,.89,.82,.7,.4,.01]);imtls=DictArray({'PGA':himls});acount=0
for distr in ('LN','BT'):
 for covs in ([.5,.3,.2,.1],[0.,0.,0.,0.]):
  vf=scientific.VulnerabilityFunction('VF','PGA',[.1,.2,.4,.6],[.05,.08,.2,.4],covs,distr);vf.init();ratios=tuple(vf.mean_loss_ratios_with_steps(2))
  for loss in ('structural','occupants'):
   model=types.SimpleNamespace(risk_functions={'groundshaking':{loss:vf}},loss_ratios={loss:ratios},hazard_imtls=imtls,risk_investigation_time=1,investigation_time=50)
   for n in (1,2,7,101,1000):
    for dt in ('float32','float64','int64'):
     val=(rng.random(n)*1000).astype(dt); assets=pd.DataFrame({'occupants_avg' if loss=='occupants' else 'value-'+loss:val});a=RiskModel.classical_risk(model,'groundshaking',loss,assets,hcurve); assert a.flags.writeable and a.flags.owndata;save('risk_'+str(acount),a); acount+=1
# B: entire sampler, separate inputs for every instance.
bcount=0
for d in (1,2,3,7,12):
 for seed in (1,8,42):
  x=rng.normal(size=(d,d));cov=x@x.T+np.eye(d)*2;mu=rng.normal(size=d); lb=mu-2;ub=mu+3
  # d=1 original sampler may not support minimax; preserve baseline limitation.
  try:
   sampler=TruncatedMVN(mu.copy(),cov.copy(),lb.copy(),ub.copy(),seed)
   for n in (1,9,33):
    a=sampler.sample(n); assert np.all(a>=lb[:,None]) and np.all(a<=ub[:,None]);save('mvn_'+str(bcount),a); bcount+=1
  except Exception as e:
   if d!=1: raise
   summary.setdefault('baseline_boundary_errors',[]).append([d,seed,type(e).__name__,str(e)])
# C/H: actual GMPE classes; all existing CSV fixture rows and IMTs.
files=root/'openquake/hazardlib/tests/gsim/data'; gcount=0
for family,model,pattern in [('BA18',BaylessAbrahamson2018(),'*.csv'),('ASO24',AristeidouEtAl2024(),'ASO24_ROTD50_*.csv'),('ASO24',AristeidouEtAl2024Geomean(),'ASO24_GEOMEAN_*.csv'),('ASO24',AristeidouEtAl2024RotD100(),'ASO24_ROTD100_*.csv')]:
 for path in sorted((files/family).glob(pattern)):
  df=pd.read_csv(path);pars=[c for c in df if c.startswith(('rup_','dist_','site_'))];imcols=[c for c in df if c not in pars+['result_type','damping']]; imts=[from_string(c.upper() if not c.startswith(('Sa_avg','AvgSA','SDi')) else c) for c in imcols];ctx=np.rec.fromarrays([df[c].to_numpy(dtype=np.float64) for c in pars],names=[c.split('_',1)[1] for c in pars]);arr=np.zeros((4,len(imts),len(ctx)));model.compute(ctx,imts,*arr)
  save(path.stem,arr); rtype=df.result_type.iloc[0]; idx={'MEAN':0,'TOTAL_STDDEV':1,'INTER_EVENT_STDDEV':2,'INTRA_EVENT_STDDEV':3}[rtype]; actual=np.exp(arr[idx].T) if idx==0 else arr[idx].T; expected=df[imcols].to_numpy(); err=np.abs(actual/expected*100-100);tol=(.1 if 'LOWESS' in path.name or 'STD' in path.name else .8) if family=='BA18' else .4
  summary['references'][path.name]={'rows':len(ctx),'imts':len(imts),'max_discrepancy_percent':float(np.nanmax(err)),'native_tolerance_percent':tol,'above_tolerance':int(np.sum(err>tol))};gcount+=1
# E2: entire conditioned() function, actual inputs contract, mocked conditioning supplier.
from openquake.hazardlib.calc import conditioned_gmfs
ecount=0
for m in (1,3):
 for n in (0,1,11,100):
  for e in (0,1,5,100):
   for trunc in (0.,2.):
    vals=rng.normal(size=(m,n,1)); cond=types.SimpleNamespace(g=4,inp=types.SimpleNamespace(imts_Y=range(m)),get_mu_tau_phi=lambda k,*args:(vals[k],None,None,''));computer=types.SimpleNamespace(E=e*2,M=m,N=n,tlw=trunc,tlb=trunc,cmaker=types.SimpleNamespace(gsims=[1,2]),_compute_mvn=lambda mu,ta,ph,E:mu+np.arange(E)[None,:]);
    with mock.patch.object(conditioned_gmfs, 'use_joint_conditioning', return_value=False):
     a=conditioned_gmfs.conditioned(computer,cond,None)[4]
    save('conditioned_'+str(ecount),a);ecount+=1
# E3: entire strip_zeros function with real DataFrame and both indexing branches.
from openquake.hazardlib.calc.gmf import GmfComputer
gmfcount=0
for n in (1,3,20):
 for e in (1,3,15):
  for m in (1,3):
   for subset in (False,True):
    events=np.arange(e,dtype='uint32')+10; sites=np.arange(n,dtype='uint32')*2;rlz=np.zeros(e,dtype='uint32');indices=np.arange(e)[::-1] if subset else None
    obj=types.SimpleNamespace(ctx=types.SimpleNamespace(sids=sites),eid=events,rlz=rlz,rlzs=np.array([0],dtype='uint32'),gmv_fields=['gmv_'+str(i) for i in range(m)],cmaker=types.SimpleNamespace(oq=types.SimpleNamespace(minimum_intensity={},sec_imts=[])))
    gmv=rng.random((n,m,e)).astype('f4');gmv[::2,:,::2]=0
    df=GmfComputer.strip_zeros(obj,{'gmv':[gmv]},indices);save('gmf_'+str(gmfcount),df.to_records(index=False));gmfcount+=1
# Additional real strip_zeros cases: true event subsets, multiple realizations,
# zero events/sites, secondary-peril filter and nontrivial identifier order.
for n in (0,1,9):
 for ids in (np.array([],dtype=int),np.array([4]),np.array([6,1,3]),np.arange(7)):
  e=len(ids); m=2; sites=np.arange(n,dtype='uint32')*7+3
  obj=types.SimpleNamespace(ctx=types.SimpleNamespace(sids=sites),eid=np.array([51,13,91,8,103,32,25],dtype='uint32'),rlz=np.array([2,1,0,2,1,0,2],dtype='uint32'),rlzs=np.array([0,1,2],dtype='uint32'),gmv_fields=['gmv_0','gmv_1'],cmaker=types.SimpleNamespace(oq=types.SimpleNamespace(minimum_intensity={'Disp':.3},sec_imts=['SP_Disp'])))
  gmv=rng.random((n,m,e)).astype('f4');gmv[::2,:,::2]=0
  sec=rng.random(n*e).astype('f4')
  df=GmfComputer.strip_zeros(obj,{'gmv':[gmv],'SP_Disp':[sec]},ids);save('gmf_'+str(gmfcount),df.to_records(index=False));gmfcount+=1
summary['counts']={'risk':acount,'mvn':bcount,'gmms_csv_files':gcount,'conditioned':ecount,'gmf':gmfcount};destination.mkdir(parents=True,exist_ok=True);np.savez_compressed(destination/'outputs.npz',**output);(destination/'summary.json').write_text(json.dumps(summary,indent=2)); print(json.dumps({'counts':summary['counts'],'references':summary['references'],'boundary':summary.get('baseline_boundary_errors')},indent=2))
