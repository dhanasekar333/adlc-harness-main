#!/usr/bin/env node
/**
 * report.mjs — renders the figma-ui-check verdict.
 *
 * Consumes the results JSON from compare.mjs (and optionally the pixel-diff
 * JSON), then:
 *   1. writes a markdown report to the given path,
 *   2. prints a concise console summary,
 *   3. exits non-zero when any element or the pixel-diff failed (CI gate).
 *
 * Usage:
 *   node report.mjs <compareResults.json> <outReport.md> [pixelDiff.json] [pageLabel]
 */

import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';

const [, , resultsPath, outMd, pixelPath, pageLabel = 'page'] = process.argv;

if (!resultsPath || !outMd) {
  process.stderr.write('usage: report.mjs <compareResults.json> <outReport.md> [pixelDiff.json] [pageLabel]\n');
  process.exit(2);
}

const results = JSON.parse(await readFile(resultsPath, 'utf8'));
let pixel = null;
if (pixelPath) {
  try { pixel = JSON.parse(await readFile(pixelPath, 'utf8')); } catch { /* optional */ }
}

const tick = (p) => (p ? '✓' : '✗');

// --- Markdown ---------------------------------------------------------------
const lines = [];
lines.push(`# Figma UI Check — ${pageLabel}`);
lines.push('');
const s = results.summary;
const overallPass = s.pass && (!pixel || pixel.pass !== false);
lines.push(`**Verdict:** ${overallPass ? '✅ PASS' : '❌ FAIL'} — ${s.passed}/${s.total} elements match.`);
lines.push('');

if (pixel) {
  if (pixel.status === 'ok') {
    lines.push(`**Pixel-diff:** ${tick(pixel.pass)} ${pixel.diffPercent}% differing (threshold ${pixel.threshold}%). ![diff](${pixel.diffImage})`);
  } else if (pixel.status === 'skipped') {
    lines.push(`**Pixel-diff:** ⏭ skipped — ${pixel.reason}. ${pixel.hint || ''}`);
  } else {
    lines.push(`**Pixel-diff:** ⚠ error — ${pixel.reason}`);
  }
  lines.push('');
}

lines.push('## Tolerances');
lines.push('```json');
lines.push(JSON.stringify(results.config, null, 2));
lines.push('```');
lines.push('');

for (const el of results.elements) {
  lines.push(`## ${tick(el.pass)} ${el.name}  \`${el.selector || ''}\``);
  if (el.error) {
    lines.push('');
    lines.push(`> **Error:** \`${el.error}\` — could not compare this element.`);
    lines.push('');
    continue;
  }
  lines.push('');
  lines.push('| Property | Figma | Live | Δ | Result |');
  lines.push('|----------|-------|------|---|--------|');
  for (const p of el.properties) {
    lines.push(`| ${p.prop} | ${p.figma} | ${p.live} | ${p.delta || p.reason || ''} | ${tick(p.pass)} |`);
  }
  lines.push('');
}

await mkdir(dirname(outMd), { recursive: true });
await writeFile(outMd, lines.join('\n'));

// --- Console ----------------------------------------------------------------
const fails = results.elements.filter((e) => !e.pass);
console.log(`\nFigma UI Check — ${pageLabel}`);
console.log(`  Elements: ${s.passed}/${s.total} pass`);
if (pixel?.status === 'ok') console.log(`  Pixel-diff: ${pixel.diffPercent}% (${tick(pixel.pass)})`);
if (pixel?.status === 'skipped') console.log(`  Pixel-diff: skipped (${pixel.reason})`);
for (const el of fails) {
  const reasons = el.error
    ? el.error
    : el.properties.filter((p) => !p.pass).map((p) => `${p.prop} ${p.delta || p.reason || ''}`).join(', ');
  console.log(`  ✗ ${el.name}: ${reasons}`);
}
console.log(`  Report: ${outMd}`);

const failCount = fails.length + (pixel?.pass === false ? 1 : 0);
console.log(`RESULT: ${overallPass ? 'PASS' : `FAIL (${failCount} mismatch${failCount === 1 ? '' : 'es'})`}`);
process.exit(overallPass ? 0 : 1);
