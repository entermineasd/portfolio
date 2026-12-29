import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const html = readFileSync(new URL('../demos/custom-order.html', import.meta.url), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const calculation = script.split('const message=document.getElementById')[0];
const calculate = runInNewContext(calculation + '\ncalculate;');

test('base price includes up to 10 non-whitespace characters', () => {
  assert.equal(calculate('12345 67890', []).total, 15000);
});
test('additional characters cost 500 won each', () => {
  const result = calculate('123456789012', []);
  assert.equal(result.excess, 2);
  assert.equal(result.total, 16000);
});
test('selected options are summed', () => {
  assert.equal(calculate('sample', [3000, 5000, 4000]).total, 27000);
});
test('Unicode normalization and code-point counting', () => {
  const result = calculate('가 😀', []);
  assert.equal(result.count, 2);
});
test('empty text and no options retain the base price', () => {
  assert.equal(calculate('', []).total, 15000);
});
