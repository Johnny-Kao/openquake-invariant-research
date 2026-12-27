import json
import pathlib
import numpy as np
a,b=[pathlib.Path(x) for x in ('baseline-output','candidate-output')]
sa=json.loads((a/'summary.json').read_text())
sb=json.loads((b/'summary.json').read_text())
assert sa['counts']==sb['counts']=={'risk':120,'mvn':45,'gmms_csv_files':15,'conditioned':64,'gmf':48}, (sa['counts'],sb['counts'])
assert sa.get('baseline_boundary_errors')==sb.get('baseline_boundary_errors')
assert sa['native_classical_tests']==sb['native_classical_tests']
assert sa['cases']==sb['cases'], [k for k in sa['cases'] if sa['cases'][k]!=sb['cases'].get(k)]
assert all(x['above_tolerance']==0 for s in (sa,sb) for x in s['references'].values()), (sa['references'],sb['references'])
with np.load(a/'outputs.npz') as aa,np.load(b/'outputs.npz') as bb:
    assert aa.files==bb.files and len(aa.files)==292
    count=0
    for k in aa.files:
        x,y=aa[k],bb[k]
        assert x.dtype==y.dtype and x.shape==y.shape and x.tobytes()==y.tobytes(), k
        count+=x.size
    print(json.dumps({'identical_arrays':len(aa.files),'elements_or_records':count,'reference_values':sum(x['rows']*x['imts'] for x in sa['references'].values()),'counts':sa['counts'],'baseline_boundary_errors':sa.get('baseline_boundary_errors'),'native_classical_tests_per_version':sa['native_classical_tests']},indent=2))
