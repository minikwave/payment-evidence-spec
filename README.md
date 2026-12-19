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

## Example
```json
{
  "transactionId": "0x266847d9...",
  "amount": "0.005",
  "currency": "USDC",
  "network": "eip155:8453",
  "status": "settled"
}
```

## Related
- [verification-core](https://github.com/minikwave/verification-core)
- [x402-evidence-check](https://github.com/minikwave/x402-evidence-check)
- [blockwave-modules](https://github.com/minikwave/blockwave-modules)
