// The page and the analyzer must split words the same way, and nonsense must give no answer.
import test from 'node:test';
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { impact, tokens } from '../docs/impact.js';
const map = JSON.parse(readFileSync(new URL('../docs/map.json', import.meta.url)));
test('splits words like analyze.py', () => assert.deepEqual(tokens('SessionCookies get_session'), ['session', 'cookie', 'get', 'session']));
test('session change starts at sessions.py', () => { const r = impact(map, 'make session cookies expire sooner'); assert.equal(r[0].path, 'src/flask/sessions.py'); assert.ok(r[0].start); });
test('nonsense gives nothing', () => assert.deepEqual(impact(map, 'zzz qqq'), []));
test('every result says why', () => assert.ok(impact(map, 'load config from file').every(r => r.why.length)));
