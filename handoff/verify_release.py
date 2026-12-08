"""Validate deliverable content; historical Python bytecode is not portable."""
from pathlib import Path
import hashlib,json,sys
def verify(d):
    d=Path(d);skipped=[];count=0
    for n,h in json.loads((d/'manifest.json').read_text()).items():
        relative=Path(n.replace('\\','/'))
        if '__pycache__' in relative.parts or relative.suffix in ('.pyc','.pyo'):
            skipped.append(n);continue
        if hashlib.sha256((d/relative).read_bytes()).hexdigest()!=h:
            raise RuntimeError(f'Bundle hash mismatch: {d}/{n}')
        count+=1
    print(f'Bundle PASS: {d.name}, {count} deliverable hashes; {len(skipped)} historical Python cache entries excluded.')
if __name__=='__main__':verify(sys.argv[1])
