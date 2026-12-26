// Ranks the files a change would touch. Used by the web page, and from the command line:
//   node docs/impact.js docs/map.json "make session cookies expire sooner"
const STOP = new Set(`a an and are as at be but by can do does for from has have if in into is it its merge pull request branch main
not of on or pr so that the then this to use used uses using was when will with make makes made fix fixes fixed add adds added remove removed
update updated change changed changes self test tests testing def class return none true false issue version bump release py`.split(/\s+/));

export function tokens(text) {
  return (text.replace(/([a-z0-9])([A-Z])/g, '$1 $2').toLowerCase().replaceAll('_', ' ').match(/[a-z][a-z0-9]+/g) || [])
    .map(w => w.length > 4 && w.endsWith('s') && !w.endsWith('ss') ? w.slice(0, -1) : w)
    .filter(w => w.length > 2 && !STOP.has(w));
}

// weights: words, history, imports, how busy the file is. Chosen on the older unseen commits only (tests/evaluate.mjs old)
const WEIGHTS = [0.6, 0.4, 0.3, 0.5];

export function impact(map, text, limit = 12, W = WEIGHTS) {
  const files = map.files, n = files.length;
  const query = [...new Set(tokens(text))].filter(w => map.idf[w]);
  if (!query.length) return [];
  const size = Math.hypot(...query.map(w => map.idf[w]));
  const match = files.map(f => query.reduce((s, w) => s + (f.words[w] || 0) * map.idf[w] / size, 0));

  // the files the description points at most directly are where the change starts
  const best = Math.max(...match);
  if (best < 0.03) return [];
  const starts = [...match.keys()].filter(i => match[i] >= best * 0.75).sort((a, b) => match[b] - match[a]).slice(0, 3);

  // how often each file changed together with a start file
  const pair = new Map(map.together.map(([a, b, c]) => [a * n + b, c]));
  const both = (a, b) => pair.get(Math.min(a, b) * n + Math.max(a, b)) || 0;
  // how many import steps away each file is: whoever imports a changed file can break
  const importers = files.map(() => []);
  map.imports.forEach(([a, b]) => importers[b].push(a));
  const steps = Array(n).fill(Infinity);
  let level = [...starts];
  level.forEach(i => steps[i] = 0);
  for (let d = 1; d <= 3 && level.length; d++) {
    level = level.flatMap(i => importers[i]).filter(i => steps[i] === Infinity && (steps[i] = d));
  }

  const busiest = Math.max(...files.map(f => f.commits));
  return files.map((f, i) => {
    const mates = starts.filter(s => s !== i).map(s => ({ s, times: both(i, s), of: files[s].commits }))
      .sort((a, b) => b.times / (b.of + 5) - a.times / (a.of + 5))[0];
    const history = mates ? mates.times / (mates.of + 5) : 0;
    const near = steps[i] === 0 ? 1 : steps[i] < 4 ? 0.5 / steps[i] : 0;
    const score = starts.includes(i) ? 1 + match[i] / best : W[0] * match[i] / best + W[1] * Math.min(1, history * 2) + W[2] * near + W[3] * f.commits / busiest;
    const why = [];
    if (starts.includes(i)) why.push('The change starts here: this file matches your words best');
    const shared = query.filter(w => f.words[w]).sort((a, b) => f.words[b] - f.words[a]).slice(0, 4);
    if (shared.length) why.push('Its code and past commits mention ' + shared.join(', '));
    if (mates && mates.times > 1) why.push(`${mates.times} of the ${mates.of} past commits to ${files[mates.s].path.split('/').pop()} changed this file too`);
    if (steps[i] === 1) why.push('Uses a file that would change');
    else if (steps[i] === 2 || steps[i] === 3) why.push(`Depends on a file that would change, through ${steps[i] - 1} other${steps[i] > 2 ? 's' : ''}`);
    if (f.commits >= busiest / 2) why.push(`Changes often: ${f.commits} past commits`);
    const users = importers[i].length;
    if (starts.includes(i) && users) why.push(`${users} other file${users > 1 ? 's use' : ' uses'} it`);
    const level = starts.includes(i) ? (users >= 5 ? 'high' : 'medium') : score >= 0.42 ? 'medium' : 'low';
    return { i, path: f.path, score, level, start: starts.includes(i), why };
  }).filter(r => r.score > 0.14 && r.why.length).sort((a, b) => b.score - a.score).slice(0, limit);
}

if (typeof process !== 'undefined' && process.argv?.[1]?.endsWith('impact.js')) {
  const { readFileSync } = await import('node:fs');
  const [, , file, ...words] = process.argv;
  for (const r of impact(JSON.parse(readFileSync(file)), words.join(' '))) console.log(`${r.level.padEnd(7)}${r.path}\n       ${r.why.join('. ')}`);
}
