# Payment Evidence Spec

Minimal open schema for payment evidence that AI agents can verify.

## Core fields
- `transactionId` / `settlementId` (string)
- `amount` (string, decimal) — always string, never Number
- `currency` / `asset`
- `payer` / `payee`
- `status` (suggested: settled | failed | pending)

## Optional fields (multi-rail)
- `network` (CAIP-2 or equivalent)
- `facilitator`
- `authorizationNonce`
- `resourceUrl`

## SoftAgent / SoftPay alignment
- Amount is always a string.
- Evidence is public refs only. Do not synthesize transaction hashes or claim settlement finality.
- SoftPay receipt ID (`rcpt_`) or x402 transaction hash can be used as `transactionId`.
- SoftAgent produces `PASSED` / `FAILED` / `NEEDS_ATTENTION` based on this evidence.
- No core dependency on SoftAgent or SoftPay.

## Offline validation

Run `node --test validate.test.mjs` and `node validate.mjs example.json` with Node 22. [schema.json](schema.json) is a JSON Schema 2020-12 document. The CLI also accepts stdin and exits 0 for valid data, 1 for invalid fields and 2 for unreadable input. It checks structure only. A well-formed payment can still be pending or failed.

Supply exactly one reference field and one currency or asset field. Keep amounts as positive decimal strings. Use `amountMinor("0.005", 6)` to obtain `"5000"` for USDC. Excess precision is rejected. Establish the expected sender, recipient, asset, network, amount and finality separately.

## Synthetic example
```json
{
  "transactionId": "rcpt_demo",
  "payer": "demo-payer",
  "payee": "demo-payee",
  "amount": "0.005",
  "currency": "USDC",
  "network": "eip155:8453",
  "status": "pending"
}
```

## Related
- [verification-core](https://github.com/minikwave/verification-core)
- [x402-evidence-check](https://github.com/minikwave/x402-evidence-check)
- [blockwave-modules](https://github.com/minikwave/blockwave-modules)
