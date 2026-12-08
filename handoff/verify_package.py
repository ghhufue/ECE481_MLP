"""Verify shipped files and official predictions without changing evidence."""
from pathlib import Path
import csv, hashlib, json, sys
sys.dont_write_bytecode=True
from verify_release import verify
R = Path(__file__).resolve().parents[1]
m = json.loads((R/'handoff/FILES_SHA256.json').read_text())
bad = [n for n,h in m.items() if not (R/n).is_file() or hashlib.sha256((R/n).read_bytes()).hexdigest()!=h]
if bad:
    raise SystemExit('Package mismatch: '+repr(bad))
for relative in ['release/formal/B0', 'release/formal/B1', 'release/final/B1']:
    verify(R/relative)
sys.path.insert(0,str(R/'reference'))
from generate import infer
data=json.loads((R/'tests/formal.json').read_text())
pred=list(csv.DictReader((R/'results/formal/predictions.csv').open()))
correct=0
for i,x in enumerate(data['inputs']):
    score=infer(x,data['cases'][0]['weights'])[0]
    assert score==int(pred[i]['score'])
    label=int(score>=128)
    assert label==int(pred[i]['prediction'])
    correct+=label==data['labels'][i]
assert len(pred)==64 and correct==64
print(f'PACKAGE PASS: {len(m)} file hashes; B0/B1/frozen manifests; official model 64/64 (100%).')
