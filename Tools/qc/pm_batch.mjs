// pm_batch.mjs - batch pixelmatch (mapbox/pixelmatch 8, MIT) for the Bubble Wash Kingdom visual QC (owner directive 2026-12-06 21:25).
// Usage: node Tools/qc/pm_batch.mjs <jobs.json>   jobs = [{id, a, b, out, threshold?}]   (a = HIS image, b = UNITY image, same size PNGs)
// Diff colours: RED = the Unity pixel is LIGHTER / paler than his, BLUE = the Unity pixel is DARKER than his (pixelmatch diffColorAlt =
// "dark on light"), faint grey = matching pixels. Prints a JSON array {id, mismatch, total, pct}.
import fs from 'fs';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = [];
for (const j of jobs) {
  const A = PNG.sync.read(fs.readFileSync(j.a));
  const B = PNG.sync.read(fs.readFileSync(j.b));
  if (A.width !== B.width || A.height !== B.height) { out.push({ id: j.id, error: `size mismatch ${A.width}x${A.height} vs ${B.width}x${B.height}` }); continue; }
  const D = new PNG({ width: A.width, height: A.height });
  const n = pixelmatch(A.data, B.data, D.data, A.width, A.height, {
    threshold: j.threshold ?? 0.1, includeAA: false, alpha: 0.12, diffColor: [255, 40, 40], diffColorAlt: [40, 140, 255],
  });
  fs.writeFileSync(j.out, PNG.sync.write(D));
  const total = A.width * A.height;
  out.push({ id: j.id, mismatch: n, total, pct: Math.round(10000 * n / total) / 100 });
}
process.stdout.write(JSON.stringify(out));
