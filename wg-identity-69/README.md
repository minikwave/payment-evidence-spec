# x402 wg-identity #69: shared evidence envelope (v2, v2.1)

Working files for the shared evidence envelope discussed in
[x402-foundation/wg-identity#69](https://github.com/x402-foundation/wg-identity/issues/69)
(two-sided settlement evidence). They live here because the working group's repository is not ours to write to.
They are independent of this repo's own `schema.json` and are not part of the working group's output unless the group adopts them.

## Contents

| Path | What it is |
|---|---|
| `v2/2026-12-27-wg-identity-69-envelope-v2.schema.json` | v2 schema exactly as posted in #69 on 2026-12-27 |
| `v2/2026-12-27-wg-identity-69-envelope-v2.fixtures.json` | v2 worked fixtures for the six derived states (10 signed records) |
| `v2.1/wg-identity-69-envelope-v2.1.patch` | unified diff from the posted v2 schema to v2.1 |
| `v2.1/wg-identity-69-envelope-v2.1.schema.json` | v2 schema with the patch applied |
| `v2.1/wg-identity-69-envelope-v2.1.vectors.json` | 32 test vectors with expected results |
| `v2.1/verify_envelope.py` | reference Verifier (test tool only) |
| `v2.1/run_vectors.py` | runs every vector; exits 0 only when all pass |

The profile string stays `x402-wg-identity-envelope/2`: every v2 signature already meets the v2.1 rules, so no signed bytes change.

## What v2.1 adds

- **SIG-ENC-1**: `signature.value` is base64url (RFC 4648 §5) without padding, with zero trailing bits (§3.5), so each byte string has one accepted spelling. Ed25519 is exactly 86 characters. Padding, `+`/`/`, whitespace and hex are malformed (`signature_encoding`) and are never decoded on a guess.
- **ASSET-ANCHOR-1**: for a `settlement_observation`, `amount.asset` (and `fee.asset`) must name the anchor's domain. EVM `eip155:<chainId>/erc20:<token>` (hex compared case-insensitively); Solana `solana:<CAIP-2 genesis reference>/token:<mint>` (base58 case-sensitive), using `$defs.solanaClusterCaip2`.
- **DECIMALS-ANCHOR-1**: `amount.decimals` must equal the anchored token's own decimals; if the lookup fails the record is `not_checked` (`decimals_lookup_failed`).
- **FEE-1**: a fee is subtracted only when `fee.asset` and `fee.decimals` equal the amount's. Never rescaled or converted.
- **CROSS-1**: two records are compared in one asset and one scale only. Different asset or decimals is `conflict` (`asset_or_scale_differs`), never a rescale; two different declared fees is `conflict` (`fee_differs`).

## Verify

```sh
cd wg-identity-69/v2.1
pip install cryptography jsonschema rfc8785
python3 run_vectors.py          # expect: 32/32 pass
```

To check that the patch turns the posted v2 schema into the v2.1 schema byte for byte:

```sh
mkdir /tmp/v21 && cp wg-identity-69/v2/2026-12-27-wg-identity-69-envelope-v2.schema.json /tmp/v21/
cd /tmp/v21 && git init -q . && git apply "$OLDPWD/wg-identity-69/v2.1/wg-identity-69-envelope-v2.1.patch"
cmp 2026-12-27-wg-identity-69-envelope-v2.schema.json "$OLDPWD/wg-identity-69/v2.1/wg-identity-69-envelope-v2.1.schema.json" && echo identical
```

## Test data

All keys are test keys: Ed25519 private key = SHA-256(UTF-8 seed label), labels in the vectors file. Chain values (block hashes, tx hashes, Solana signatures, slots, request hashes, terms digests) are synthetic and illustrative; they do not claim any real settlement. `tokenDecimals` in the vectors file stands in for the on-chain decimals lookup (USDC on Base Sepolia and on Solana mainnet are 6; `0x…a1` is a synthetic token).

License: MIT for the files in this folder. No hosted CI; run the check locally.
