const test = require('node:test');
const assert = require('node:assert/strict');
const { parseSnapshots } = require('../api/ask');

test('resolves a deduplicated platform snapshot to the exact source platform and date', () => {
  const files = {
    Instagram: [
      '=== Instagram | Privacy Policy | as of 2022-09-30 | SAME TEXT AS Facebook 2022-09-30 ===',
      '=== Instagram | Privacy Policy | as of 2023-03-31 | SAME TEXT AS Facebook 2023-03-31 ==='
    ].join('\n'),
    Facebook: [
      '=== Facebook | Privacy Policy | as of 2022-09-30 ===',
      'We collect account and device information.',
      '=== Facebook | Privacy Policy | as of 2023-03-31 ===',
      'We retain account information for as long as needed.'
    ].join('\n')
  };
  const snapshots = parseSnapshots(files.Instagram, name => files[name]);
  assert.equal(snapshots[0].as_of, '2022-09-30');
  assert.match(snapshots[0].text, /collect account and device information/);
  assert.match(snapshots[1].text, /retain account information/);
});

test('does not resolve aliases to an unrelated date', () => {
  const files = {
    Instagram: '=== Instagram | Privacy Policy | as of 2022-09-30 | SAME TEXT AS Facebook 2022-09-30 ===',
    Facebook: '=== Facebook | Privacy Policy | as of 2023-03-31 ===\nOnly a later snapshot.'
  };
  const snapshots = parseSnapshots(files.Instagram, name => files[name]);
  assert.equal(snapshots[0].text, '');
});
