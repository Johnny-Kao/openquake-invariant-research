"""Exercise the actual public checksum, CLI and lookup call paths."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
from unittest import mock

import h5py
from openquake.commonlib import readinput
from openquake.commands import checksum

root = Path(readinput.__file__).parents[1] / 'qa_tests_data'
results = []
with tempfile.TemporaryDirectory() as td:
    with mock.patch.object(readinput.config.directory, 'mosaic_dir', str(root/'mosaic')):
        for rel in ('classical/case_01/job.ini', 'event_based/case_16/job.ini', 'event_based_risk/case_02/job.ini'):
            path = root/rel
            oq = readinput.get_oqparam(str(path))
            with h5py.File(Path(td)/'checksum.hdf5', 'w') as h5:
                expected = readinput.get_checksum32(oq, h5)
                assert h5.attrs['checksum32'] == expected
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                checksum.main(str(path))
            assert int(out.getvalue().strip()) == expected
            with mock.patch.object(readinput.logs, 'dbcmd', return_value=42) as db:
                assert readinput.jobs_from_inis([str(path)]) == {'success': [42], 'error': ''}
                db.assert_called_once_with('get_job_id_from_checksum', expected)
            results.append(dict(job=rel, checksum=expected, file_count=len(oq._input_files)))
print(json.dumps(results, indent=2))
