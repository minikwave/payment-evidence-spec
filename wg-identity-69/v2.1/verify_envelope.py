"""Reference Verifier for x402 wg-identity #69 envelope v2.1 (SIG-ENC-1, ASSET-ANCHOR-1,
DECIMALS-ANCHOR-1, FEE-1, CROSS-1) plus the six v2 derived states. Python 3, deps:
cryptography, jsonschema, rfc8785. MIT. Test tool only."""
import base64, binascii, hashlib, json, re, sys
import jsonschema, rfc8785
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

B64U = re.compile(r'^(?:[A-Za-z0-9_-]{4})*(?:[A-Za-z0-9_-]{2,3})?$')
ED_SIG = re.compile(r'^[A-Za-z0-9_-]{85}[AQgw]$')

def b64u_strict(s):
    """Decode unpadded base64url; raise ValueError on anything non-canonical."""
    if not isinstance(s, str) or not B64U.match(s):
        raise ValueError('alphabet/padding/length')
    raw = base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
    if base64.urlsafe_b64encode(raw).rstrip(b'=').decode() != s:
        raise ValueError('non-zero trailing bits')
    return raw

def jwk_thumbprint(j):
    m = json.dumps({"crv": j["crv"], "kty": j["kty"], "x": j["x"]}, separators=(',', ':'))
    return base64.urlsafe_b64encode(hashlib.sha256(m.encode()).digest()).rstrip(b'=').decode()

class Verifier:
    def __init__(self, schema, keys, token_decimals=None):
        self.schema = schema
        self.v = jsonschema.Draft202012Validator(schema)
        self.sol = schema["$defs"]["solanaClusterCaip2"]["const"]
        self.keys = {}
        for tp, j in keys.items():
            assert jwk_thumbprint(j) == tp, tp
            self.keys[tp] = Ed25519PublicKey.from_public_bytes(b64u_strict(j["x"]))
        self.dec = {k.lower() if k.startswith('eip155:') else k: v for k, v in (token_decimals or {}).items()}

    def asset_domain_ok(self, asset, anchor):
        if anchor["rail"] == "evm":
            m = re.fullmatch(r'eip155:([1-9][0-9]*)/erc20:(0x[0-9a-fA-F]{40})', asset)
            return bool(m) and int(m.group(1)) == anchor["chainId"] and m.group(2).lower() == anchor["token"].lower()
        m = re.fullmatch(r'solana:([1-9A-HJ-NP-Za-km-z]{32})/token:([1-9A-HJ-NP-Za-km-z]{32,44})', asset)
        return bool(m) and m.group(1) == self.sol.get(anchor["cluster"]) and m.group(2) == anchor["mint"]

    def asset_key(self, asset):
        return asset.lower() if asset.startswith('eip155:') else asset

    def check_record(self, r):
        """Return (ok, reason). Order: SIG-ENC-1 -> schema -> signature -> asset/fee/decimals."""
        sig = r.get("signature", {})
        try:
            raw = b64u_strict(sig.get("value"))
            if sig.get("alg") == "Ed25519" and (len(raw) != 64 or not ED_SIG.match(sig["value"])):
                raise ValueError('ed25519 length')
        except (ValueError, binascii.Error):
            return False, "signature_encoding"
        errs = sorted(self.v.iter_errors(r), key=lambda e: list(e.path))
        if errs:
            return False, "schema:" + "/".join(map(str, errs[0].absolute_path))
        key = self.keys.get(r["signerKey"]["thumbprint"])
        if key is None:
            return False, "unknown_key"
        signed = {k: v for k, v in r.items() if k not in ("signature", "verifierCheck")}
        try:
            key.verify(raw, rfc8785.dumps(signed))
        except InvalidSignature:
            return False, "signature_invalid"
        if r["kind"] == "settlement_observation":
            a = r["amount"]
            if not self.asset_domain_ok(a["asset"], r["anchor"]):
                return False, "asset_anchor_mismatch"
            if "fee" in r:
                f = r["fee"]
                if self.asset_key(f["asset"]) != self.asset_key(a["asset"]):
                    return False, "fee_asset_mismatch"
                if f["decimals"] != a["decimals"]:
                    return False, "fee_decimals_mismatch"
            d = self.dec.get(self.asset_key(a["asset"]))
            if d is not None and d != a["decimals"]:
                return False, "decimals_anchor_mismatch"
        return True, "ok"

    def derive(self, records):
        """Return {'result': 'rejected', reasons} or {'state': ..., 'why': ...}."""
        bad = [(r.get("side"), *self.check_record(r)) for r in records]
        bad = [(s, why) for s, ok, why in bad if not ok]
        if bad:
            return {"result": "rejected", "reasons": [f"{s}:{w}" for s, w in bad]}
        checked = [r for r in records if r.get("verifierCheck", {}).get("status") == "passed"]
        unchecked = [r for r in records if r.get("verifierCheck", {}).get("status") != "passed"]
        if not checked:
            return {"state": "not_evaluated"}
        sides = {r["side"] for r in records}
        if len(records) == 1 or len(sides) == 1:
            return {"state": "one_side_only"}
        if len({r["signerKey"]["thumbprint"] for r in records}) == 1:
            return {"state": "single_key_control"}
        if unchecked:
            return {"state": "second_present_unverifiable"}
        p = next(r for r in records if r["side"] == "payer")
        q = next(r for r in records if r["side"] == "payee")
        if p["subject"].get("paymentReference") != q["subject"].get("paymentReference"):
            return {"state": "conflict", "why": "reference_differs"}
        pa, qa = p["amount"], q["amount"]
        if self.asset_key(pa["asset"]) != self.asset_key(qa["asset"]) or pa["decimals"] != qa["decimals"]:
            return {"state": "conflict", "why": "asset_or_scale_differs"}
        fees = [r["fee"]["value"] for r in (p, q) if "fee" in r]
        if len(fees) == 2 and fees[0] != fees[1]:
            return {"state": "conflict", "why": "fee_differs"}
        diff = int(pa["value"]) - int(qa["value"])
        if diff == 0 or (fees and diff == int(fees[0])):
            return {"state": "agree"}
        return {"state": "conflict", "why": "amount_differs"}
