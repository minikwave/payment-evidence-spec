import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const schema = JSON.parse(readFileSync(new URL('./schema.json', import.meta.url), 'utf8'));

// The fields and constraints used here come from the local schema, not from a payment provider.
export function validateEvidence(evidence) {
  if (!evidence || typeof evidence !== 'object' || Array.isArray(evidence)) {
    return { valid: false, errors: ['Expected an object'] };
  }
  const errors = [];
  const present = name => Object.hasOwn(evidence, name);
  for (const key of schema.required) {
    if (!present(key)) errors.push('Missing ' + key);
  }
  for (const { oneOf } of schema.allOf) {
    const names = oneOf.map(item => item.required[0]);
    if (names.filter(present).length !== 1) errors.push('Supply exactly one of ' + names.join(', '));
  }
  for (const [name, field] of Object.entries(schema.properties)) {
    if (!present(name)) continue;
    const value = evidence[name];
    if (typeof value !== field.type || (field.pattern && !new RegExp(field.pattern).test(value))
      || (field.enum && !field.enum.includes(value))) errors.push('Invalid ' + name);
  }
  return { valid: errors.length === 0, errors };
}

export function amountMinor(amount, decimals) {
  if (!Number.isInteger(decimals) || decimals < 0 || decimals > 36 ||
    typeof amount !== 'string' || !new RegExp(schema.properties.amount.pattern).test(amount)) {
    throw new RangeError('Positive decimal string and asset precision required');
  }
  const [whole, fraction = ''] = amount.split('.');
  if (fraction.length > decimals) throw new RangeError('Too many fractional digits');
  return BigInt(whole + fraction.padEnd(decimals, '0')).toString();
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const result = validateEvidence(JSON.parse(readFileSync(process.argv[2] ?? 0, 'utf8')));
    console.log(JSON.stringify(result));
    if (!result.valid) process.exitCode = 1;
  } catch {
    console.error('Provide a readable JSON file or JSON on stdin');
    process.exitCode = 2;
  }
}
