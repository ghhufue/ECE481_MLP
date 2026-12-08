"""Read-only acceptance checks of retained evidence; no build or board access."""
from pathlib import Path
import csv, hashlib, json, zipfile

R = Path(__file__).resolve().parents[1]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

frozen = R / 'release/final/B1'
manifest = json.loads((frozen / 'manifest.json').read_text())
assert all(sha(frozen / n) == h for n, h in manifest.items())
snapshot = R / 'release/final/technical_snapshot.zip'
assert sha(snapshot) == json.loads((snapshot.parent / 'snapshot_sha256.json').read_text())[snapshot.name]
with zipfile.ZipFile(snapshot) as z:
    assert z.testzip() is None
    snapshot_files = len(z.namelist())
with zipfile.ZipFile(frozen / 'source.zip') as z:
    compared = [n for n in z.namelist() if n.startswith(('hls/', 'vitis/', 'vivado/', 'common/mlp_numeric', 'host/serial_client', 'reference/generate')) and (R / n).is_file()]
    assert all(z.read(n) == (R / n).read_bytes() for n in compared)

runs = json.loads((R / 'results/final/board_validation.json').read_text())['runs']
checks = {}
for variant, relative in runs.items():
    run = R / relative
    provenance = json.loads((run / 'release_manifest.json').read_text())
    for name in ['mlp.bit', 'mlp.xsa', 'mlp.elf', 'ps7_init.tcl']:
        assert sha(R / 'release/formal' / variant / name) == provenance[name]
        if variant == 'B1':
            assert sha(frozen / name) == provenance[name]
    total = 0
    for batch_size in [1, 7, 64]:
        path = run / f'batch{batch_size}.csv'
        rows = list(csv.DictReader(path.open()))
        assert len(rows) == 6400
        ys, ticks = {}, {}
        for line in Path(str(path) + '.uart.log').read_text().splitlines():
            if ' RX Y ' in line:
                p = line.split(' RX Y ')[1].split()
                key = (int(p[0]), int(p[1]))
                assert key not in ys
                ys[key] = tuple(map(int, p[2:]))
            elif ' RX T ' in line:
                b, t = map(int, line.split(' RX T ')[1].split())
                assert b not in ticks
                ticks[b] = t
        offsets = {}
        for row in rows:
            b = int(row['batch'])
            i = offsets.get(b, 0)
            offsets[b] = i + 1
            score, label = int(row['score']), int(row['label'])
            assert ys[(b, i)] == (score, label)
            assert score == int(row['expected']) and label == int(score >= 128)
            assert row['match'] == 'True'
            assert ticks[b] == int(row['arm_ticks'])
            assert abs(float(row['arm_seconds']) - ticks[b] / 325000000) < 1e-15
        assert {int(a['weights']) for a in rows} == set(range(5))
        assert {int(a['mode']) for a in rows} == {0, 1}
        total += len(rows)
    checks[variant] = {'csv_rows_matched_to_raw_UART': total, 'mismatches': 0, 'artifact_provenance': 'PASS'}

for variant in ['B0', 'B1', 'B2', 'Q12', 'Q8']:
    log = (R / 'results/formal' / variant / 'hls.log').read_text(errors='replace')
    assert 'co-simulation finished: PASS' in log
    assert 'Generated output file' in log
    fresh = (R / 'results/formal' / variant / 'revalidate_20261127.log').read_text(errors='replace')
    assert 'co-simulation finished: PASS' in fresh
cold = json.loads((R / 'results/final/cold_power_cycle.json').read_text())
assert cold['comparisons'] == 640 and cold['mismatches'] == 0
assert all(sha(frozen / n) == h for n, h in cold['artifact_sha256'].items())
out = dict(audit_date='2026-11-27', scope='Existing evidence only; no rebuild or board retest',
           frozen_manifest_entries=len(manifest), frozen_manifest='PASS',
           unchanged_source_files_checked=len(compared), snapshot_files=snapshot_files,
           snapshot_hash_location='release/final/snapshot_sha256.json', snapshot_crc='PASS', board=checks,
           five_HLS_log_checks='PASS', cold_replay_provenance='PASS for identical executables; historical 2026-11-25 model')
(R / 'results/final/acceptance_integrity.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(out, indent=2))
