import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { amountMinor, validateEvidence } from './validate.mjs';

const example = JSON.parse(readFileSync(new URL('./example.json', import.meta.url)));
test('accept public receipt references, including pending', () => {
  for (const status of ['pending', 'settled', 'failed']) {
    assert.equal(validateEvidence({...example, status}).valid, true);
  }
});
test('alternative identifiers and asset fields', () => {
  const {transactionId, currency, ...fields} = example;
  assert.equal(validateEvidence({...fields, settlementId:transactionId, asset:currency}).valid, true);
  assert.equal(validateEvidence(fields).valid, false);
});
for (const patch of [{amount:0.005}, {amount:'0'}, {amount:'0.000'}, {amount:'1e3'},
  {payer:''}, {payee:' '}, {asset:'EUR'}, {settlementId:'conflict'}, {status:'confirmed'}]) {
  test('reject ' + JSON.stringify(patch), () => {
    assert.equal(validateEvidence({...example, ...patch}).valid, false);
  });
}
test('lossless minor units', () => {
  assert.equal(amountMinor('0.005', 6), '5000');
  assert.equal(amountMinor('9007199254740993.000001', 6), '9007199254740993000001');
  assert.throws(() => amountMinor('0.0000001', 6));
  assert.throws(() => amountMinor(0.005, 6));
});
