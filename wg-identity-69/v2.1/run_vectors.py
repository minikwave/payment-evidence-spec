"""Run the x402 wg-identity #69 envelope v2.1 test vectors against the reference Verifier.
Usage: pip install cryptography jsonschema rfc8785 && python3 run_vectors.py
Exit code 0 only when every vector's derived result equals its `expected`. MIT. Test tool only."""
import json, sys, os
from verify_envelope import Verifier

here = os.path.dirname(os.path.abspath(__file__))
schema = json.load(open(os.path.join(here, "wg-identity-69-envelope-v2.1.schema.json")))
vec = json.load(open(os.path.join(here, "wg-identity-69-envelope-v2.1.vectors.json")))
keys = {}
for group in ("v2Fixtures", "v21New"):
    keys.update(vec["keys"][group])
V = Verifier(schema, keys, vec["tokenDecimals"]["map"])
fails = 0
for v in vec["vectors"]:
    got = V.derive(v["records"])
    ok = got == v["expected"]
    fails += not ok
    print("PASS" if ok else "FAIL", v["id"], "" if ok else f"got={got} expected={v['expected']}")
print(f"{len(vec['vectors']) - fails}/{len(vec['vectors'])} pass")
sys.exit(1 if fails else 0)
