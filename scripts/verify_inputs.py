"""Read-only whole-artifact identity recheck against the preserved intake receipt."""
import argparse
import hashlib
import json
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--inputs',type=Path,required=True)
args=parser.parse_args()
root=Path(__file__).resolve().parent.parent
receipt=json.loads((root/'evidence/intake-identity.json').read_text(encoding='utf-8'))
checks=[]
for item in receipt['inputs']:
    path=args.inputs/item['name']
    actual=None
    if path.is_file():
        digest=hashlib.sha256()
        with path.open('rb') as handle:
            while chunk:=handle.read(1048576):
                digest.update(chunk)
        actual=digest.hexdigest()
    checks.append({'name':item['name'],'expected':item['sha256'],'actual':actual,'passed':actual==item['sha256']})
passed=all(item['passed'] for item in checks)
print(json.dumps({'unchanged':passed,'checks':checks,'scope':'Identity only. Original receipts and current acceptance gates are not rewritten.'},indent=2))
raise SystemExit(not passed)
