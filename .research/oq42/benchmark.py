"""Benchmark exact _checksum function bodies without Engine dependencies."""
import argparse
import ast
import gc
import json
import os
from pathlib import Path
import random
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
import zipfile
import zlib

HERE = Path(__file__).resolve().parent


def load(path):
    node = next(n for n in ast.parse(Path(path).read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == '_checksum')
    ns = {'os': os, 'zlib': zlib}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), ns)
    return ns['_checksum']


def run(fn, paths, repeats=1):
    w, c = time.perf_counter_ns(), time.process_time_ns()
    for _ in range(repeats):
        val = fn(paths)
    return [(time.perf_counter_ns()-w)/repeats/1e6,
            (time.process_time_ns()-c)/repeats/1e6, val]


def worker(source, path):
    fn = load(source)
    before = int(next(line.split()[1] for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("VmHWM:")))
    val = fn([path])
    after = int(next(line.split()[1] for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("VmHWM:")))
    print(json.dumps(dict(checksum=val, before_kib=before, peak_kib=after)))


def bench(a, b, paths, repeats=1, n=7):
    # Warm page cache. This does not imply exclusive access to the machine.
    expected = a(paths)
    assert b(paths) == expected
    samples = []
    for i in range(n):
        order = [('A', a), ('A2', a), ('B', b)]
        random.Random(i).shuffle(order)
        row = {label: run(fn, paths, repeats) for label, fn in order}
        assert all(v[2] == expected for v in row.values())
        samples.append(row)
    peak = {}
    for label, fn in [('A', a), ('B', b)]:
        gc.collect()
        tracemalloc.start()
        assert fn(paths) == expected
        peak[label] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
    return dict(samples=samples, repeats=repeats, checksum=expected,
                traced_peak_bytes=peak,
                median_ms={k: [statistics.median(s[k][i] for s in samples)
                               for i in (0, 1)] for k in ('A', 'A2', 'B')},
                ratio_B_A=statistics.median(s['B'][0]/s['A'][0]
                                           for s in samples),
                ratio_A2_A=statistics.median(s['A2'][0]/s['A'][0]
                                            for s in samples))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', default=str(HERE/'baseline_readinput.py'))
    p.add_argument('--candidate', default=str(HERE/'replacement/openquake/commonlib/readinput.py'))
    p.add_argument('--qa-root', type=Path, required=False)
    p.add_argument('--worker', nargs=2)
    args = p.parse_args()
    if args.worker:
        worker(*args.worker)
        return
    allowed = os.sched_getaffinity(0)
    os.sched_setaffinity(0, {min(allowed)})
    a, b = load(args.baseline), load(args.candidate)
    res = {'environment': {'python': sys.version, 'zlib': zlib.ZLIB_RUNTIME_VERSION,
                           'affinity': list(os.sched_getaffinity(0)),
                           'memory_limit': Path('/sys/fs/cgroup/memory.max').read_text().strip() if Path('/sys/fs/cgroup/memory.max').exists() else 'unavailable',
                           'cpu_limit': Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').exists() else 'unavailable',
                           'loadavg': os.getloadavg()}, 'cases': {}}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for size in (4096, 1024*1024, 64*1024*1024, 256*1024*1024):
            path = td / 'test.bin'
            block = random.Random(42).randbytes(1024*1024)
            with path.open('wb') as f:
                for _ in range(size//len(block)):
                    f.write(block)
                f.write(block[:size%len(block)])
            result = bench(a, b, [str(path)], repeats=100 if size == 4096 else 1)
            if size >= 64*1024*1024:
                result['isolated_rss'] = {
                    k: json.loads(subprocess.check_output([sys.executable, __file__, '--worker', s, str(path)]))
                    for k, s in [('A', args.baseline), ('B', args.candidate)]}
                assert result['isolated_rss']['A']['checksum'] == result['isolated_rss']['B']['checksum']
            res['cases'][str(size)] = result
        # Use the exact native repository fixtures rather than a copied ZIP.
        if args.qa_root is None:
            raise ValueError('--qa-root is required for benchmark')
        names = ['mosaic/aelo_boundaries.gpkg', 'global_risk/geoBoundariesCGAZ_ADM0.gpkg',
                 'scenario_risk/conditioned/vulnerability_number.xml']
        fixture_paths = [args.qa_root / n for n in names]
        assert all(f.is_file() for f in fixture_paths), fixture_paths
        res['cases']['real_QA_files'] = bench(a, b, [str(f) for f in fixture_paths])
        res['cases']['real_QA_files']['files'] = [[n, f.stat().st_size] for n, f in zip(names, fixture_paths)]
        # Differential controls, including empty/nonstandard seed and file order.
        rng = random.Random(17)
        paths = []
        sizes = (0, 1, 2, 4095, 65535, 65536, 65537, 131072, 1048575, 1048576, 1048577, 2097152)
        for i, size in enumerate(sizes):
            path = td/f'boundary-{i}.bin'
            path.write_bytes(rng.randbytes(size))
            paths.append(str(path))
        count = 0
        seeds = [0, 1, -1, 0xffffffff, 0xfffffff0, 2**64+1] + [rng.randrange(2**32) for _ in range(25)]
        for seed in seeds:
            for path in paths:
                assert a([path], seed) == b([path], seed)
                count += 1
            for seq in [paths, paths[::-1], ['<in-memory>'], [], [paths[0], paths[1], paths[0]]]:
                assert a(seq, seed) == b(seq, seed)
                count += 1
        res['differential_comparisons'] = count
    (HERE/'results.json').write_text(json.dumps(res, indent=2))
    for k, v in res['cases'].items():
        print(k, v['median_ms'], v['traced_peak_bytes'], v.get('isolated_rss'), flush=True)
    print('Differential comparisons:', count)


if __name__ == '__main__':
    main()
