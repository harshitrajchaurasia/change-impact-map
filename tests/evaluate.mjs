// How good is it? Uses only the first line of real commits the map has never seen, and checks which files they really changed.
//   node tests/evaluate.mjs docs/map.json new     the newest half of the unseen commits: the result to quote
//   node tests/evaluate.mjs docs/map.json old     the older half: the only one to look at while changing the weights
import { readFileSync } from 'node:fs';
import { impact } from '../docs/impact.js';
const map = JSON.parse(readFileSync(process.argv[2]));
const busy = map.files.map((f, i) => [f.commits, i]).sort((a, b) => b[0] - a[0]).map(x => x[1]);  // baseline: always name the busiest files
const middle = Math.ceil(map.tests.length / 2), tests = process.argv[3] === 'old' ? map.tests.slice(middle) : map.tests.slice(0, middle);
const n = tests.length, score = { top1: 0, top5: 0, top10: 0, base5: 0, base10: 0, none: 0 };
for (const t of tests) {
  const got = impact(map, t.message, 10).map(r => r.i), hit = list => list.some(i => t.files.includes(i));
  if (!got.length) score.none++;
  if (hit(got.slice(0, 1))) score.top1++;
  if (hit(got.slice(0, 5))) score.top5++;
  if (hit(got)) score.top10++;
  if (hit(busy.slice(0, 5))) score.base5++;
  if (hit(busy.slice(0, 10))) score.base10++;
}
console.log(`${n} unseen commits`);
for (const [k, v] of Object.entries(score)) console.log(k.padEnd(7), v, Math.round(100 * v / n) + '%');
