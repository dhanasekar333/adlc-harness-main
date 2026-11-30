#!/usr/bin/env node
/**
 * pixel-diff.mjs — full-page visual backstop for figma-ui-check.
 *
 * Overlays a Figma reference screenshot on a live Playwright screenshot and
 * reports the percentage of differing pixels, writing a diff heatmap PNG.
 *
 * Depends on `pixelmatch` and `pngjs`. They are NOT required for the
 * property-level comparison, so if they are missing this script degrades
 * gracefully: it prints an install hint and exits 0 with status "skipped"
 * rather than failing the whole run.
 *
 * Usage:
 *   node pixel-diff.mjs <figmaPng> <livePng> <outDiffPng> [maxDiffPercent]
 * Emits a single JSON line on stdout:
 *   { "status": "ok", "diffPercent": 1.83, "pass": true, "diffImage": "...png" }
 *   { "status": "skipped", "reason": "pixelmatch/pngjs not installed", ... }
 */

const [, , figmaPng, livePng, outDiff, maxPctArg] = process.argv;
const maxPct = maxPctArg ? parseFloat(maxPctArg) : 2;

function emit(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n');
}

if (!figmaPng || !livePng || !outDiff) {
  process.stderr.write('usage: pixel-diff.mjs <figmaPng> <livePng> <outDiffPng> [maxDiffPercent]\n');
  process.exit(2);
}

let pixelmatch, PNG;
try {
  ({ default: pixelmatch } = await import('pixelmatch'));
  ({ PNG } = await import('pngjs'));
} catch {
  emit({
    status: 'skipped',
    reason: 'pixelmatch/pngjs not installed',
    hint: 'Run `npm i -D pixelmatch pngjs` in the frontend project to enable the visual pixel-diff backstop.',
    pass: null,
  });
  process.exit(0);
}

const { readFile, writeFile } = await import('node:fs/promises');

function read(path) {
  return readFile(path).then((buf) => PNG.sync.read(buf));
}

try {
  const [a, b] = await Promise.all([read(figmaPng), read(livePng)]);
  // Compare on the overlapping region; mismatched canvas sizes are common
  // because Figma frames and live viewports rarely match to the pixel.
  const width = Math.min(a.width, b.width);
  const height = Math.min(a.height, b.height);

  const crop = (img) => {
    if (img.width === width && img.height === height) return img.data;
    const out = Buffer.alloc(width * height * 4);
    for (let y = 0; y < height; y++) {
      img.data.copy(out, y * width * 4, y * img.width * 4, y * img.width * 4 + width * 4);
    }
    return out;
  };

  const aData = crop(a);
  const bData = crop(b);
  const diff = new PNG({ width, height });

  const mismatched = pixelmatch(aData, bData, diff.data, width, height, { threshold: 0.1 });
  const diffPercent = (mismatched / (width * height)) * 100;

  await writeFile(outDiff, PNG.sync.write(diff));
  emit({
    status: 'ok',
    width,
    height,
    mismatchedPixels: mismatched,
    diffPercent: Number(diffPercent.toFixed(2)),
    pass: diffPercent <= maxPct,
    threshold: maxPct,
    diffImage: outDiff,
  });
} catch (err) {
  emit({ status: 'error', reason: err.message, pass: false });
  process.exit(2);
}
