#!/usr/bin/env node
/**
 * compare.mjs — property-level comparator for figma-ui-check.
 *
 * Reads an "observations" JSON (from a file arg or stdin) describing, for each
 * mapped element, the Figma spec and the live computed styles. Emits a results
 * JSON with a per-property verdict and an overall pass/fail.
 *
 * The model never does this math — it gathers raw values via MCP and hands them
 * here. Color distance, tolerance bands, and typography normalization all live
 * in this file so the verdict is deterministic and unit-testable.
 *
 * Input shape:
 * {
 *   "config": { ...tolerance overrides..., "skip": ["letterSpacing"] },
 *   "elements": [
 *     {
 *       "name": "Submit button",
 *       "node": "123:45",
 *       "selector": "button.approve",
 *       "status": "ok",                       // or FIGMA_NODE_MISSING / SELECTOR_AMBIGUOUS
 *       "figma": { "fontSize": 16, "color": "#06C", "paddingTop": 12, ... },
 *       "live":  { "fontSize": "16px", "color": "rgb(10,111,212)", ... }
 *     }
 *   ]
 * }
 *
 * Usage:
 *   node compare.mjs observations.json            # write results to stdout
 *   cat observations.json | node compare.mjs       # read from stdin
 */

export const DEFAULT_CONFIG = {
  pxTolerance: 1, // size / spacing / font-size / letter-spacing, in px
  lineHeightTolerance: 0.05, // unitless ratio
  colorDeltaE: 2, // CIEDE2000 perceptual distance
  skip: [], // property names to ignore entirely
};

// Properties grouped by how they are compared.
const PX_PROPS = [
  'width', 'height', 'fontSize', 'letterSpacing',
  'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft',
];
const COLOR_PROPS = ['color', 'backgroundColor', 'borderColor'];
const EXACT_PROPS = ['fontFamily', 'fontWeight'];
const RATIO_PROPS = ['lineHeight'];

// ---------------------------------------------------------------------------
// Color: parse → RGB → CIELAB → CIEDE2000
// ---------------------------------------------------------------------------

/** Parse hex (#rgb/#rrggbb/#rrggbbaa), rgb()/rgba(), or {r,g,b} into [r,g,b] 0-255. */
export function parseColor(value) {
  if (value == null) return null;
  if (typeof value === 'object') {
    // Figma fill object — channels may be 0-1 or 0-255.
    const scale = (c) => (c <= 1 ? Math.round(c * 255) : Math.round(c));
    if ('r' in value && 'g' in value && 'b' in value) {
      return [scale(value.r), scale(value.g), scale(value.b)];
    }
    return null;
  }
  const s = String(value).trim().toLowerCase();
  if (s === 'transparent') return [0, 0, 0];

  if (s.startsWith('#')) {
    let hex = s.slice(1);
    if (hex.length === 3) hex = hex.split('').map((c) => c + c).join('');
    if (hex.length === 4) hex = hex.split('').map((c) => c + c).join('').slice(0, 6);
    if (hex.length >= 6) {
      return [
        parseInt(hex.slice(0, 2), 16),
        parseInt(hex.slice(2, 4), 16),
        parseInt(hex.slice(4, 6), 16),
      ];
    }
    return null;
  }
  const m = s.match(/rgba?\(([^)]+)\)/);
  if (m) {
    const parts = m[1].split(/[,\s/]+/).filter(Boolean).map(Number);
    if (parts.length >= 3) return [parts[0], parts[1], parts[2]];
  }
  return null;
}

function rgbToXyz([r, g, b]) {
  let [R, G, B] = [r, g, b].map((v) => {
    v /= 255;
    return v > 0.04045 ? Math.pow((v + 0.055) / 1.055, 2.4) : v / 12.92;
  });
  R *= 100; G *= 100; B *= 100;
  return [
    R * 0.4124 + G * 0.3576 + B * 0.1805,
    R * 0.2126 + G * 0.7152 + B * 0.0722,
    R * 0.0193 + G * 0.1192 + B * 0.9505,
  ];
}

export function rgbToLab(rgb) {
  let [x, y, z] = rgbToXyz(rgb);
  x /= 95.047; y /= 100.0; z /= 108.883;
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  [x, y, z] = [f(x), f(y), f(z)];
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
}

/** CIEDE2000 color difference between two RGB triplets. */
export function deltaE2000(rgb1, rgb2) {
  const [L1, a1, b1] = rgbToLab(rgb1);
  const [L2, a2, b2] = rgbToLab(rgb2);
  const rad = Math.PI / 180;
  const deg = 180 / Math.PI;

  const avgL = (L1 + L2) / 2;
  const C1 = Math.hypot(a1, b1);
  const C2 = Math.hypot(a2, b2);
  const avgC = (C1 + C2) / 2;
  const G = 0.5 * (1 - Math.sqrt(Math.pow(avgC, 7) / (Math.pow(avgC, 7) + Math.pow(25, 7))));
  const a1p = a1 * (1 + G);
  const a2p = a2 * (1 + G);
  const C1p = Math.hypot(a1p, b1);
  const C2p = Math.hypot(a2p, b2);
  const avgCp = (C1p + C2p) / 2;

  const h1p = (Math.atan2(b1, a1p) * deg + 360) % 360;
  const h2p = (Math.atan2(b2, a2p) * deg + 360) % 360;

  const dLp = L2 - L1;
  const dCp = C2p - C1p;
  let dhp = 0;
  if (C1p * C2p !== 0) {
    dhp = h2p - h1p;
    if (dhp > 180) dhp -= 360;
    else if (dhp < -180) dhp += 360;
  }
  const dHp = 2 * Math.sqrt(C1p * C2p) * Math.sin((dhp * rad) / 2);

  let avghp = h1p + h2p;
  if (C1p * C2p !== 0) {
    if (Math.abs(h1p - h2p) > 180) avghp += h1p + h2p < 360 ? 360 : -360;
    avghp /= 2;
  }

  const T = 1
    - 0.17 * Math.cos((avghp - 30) * rad)
    + 0.24 * Math.cos(2 * avghp * rad)
    + 0.32 * Math.cos((3 * avghp + 6) * rad)
    - 0.20 * Math.cos((4 * avghp - 63) * rad);

  const dTheta = 30 * Math.exp(-Math.pow((avghp - 275) / 25, 2));
  const Rc = 2 * Math.sqrt(Math.pow(avgCp, 7) / (Math.pow(avgCp, 7) + Math.pow(25, 7)));
  const Sl = 1 + (0.015 * Math.pow(avgL - 50, 2)) / Math.sqrt(20 + Math.pow(avgL - 50, 2));
  const Sc = 1 + 0.045 * avgCp;
  const Sh = 1 + 0.015 * avgCp * T;
  const Rt = -Math.sin(2 * dTheta * rad) * Rc;

  return Math.sqrt(
    Math.pow(dLp / Sl, 2)
    + Math.pow(dCp / Sc, 2)
    + Math.pow(dHp / Sh, 2)
    + Rt * (dCp / Sc) * (dHp / Sh),
  );
}

// ---------------------------------------------------------------------------
// Value normalization
// ---------------------------------------------------------------------------

/** Strip "px"/units and return a number, or null if not numeric. */
export function toPx(value) {
  if (value == null) return null;
  if (typeof value === 'number') return value;
  const m = String(value).match(/-?[\d.]+/);
  return m ? parseFloat(m[0]) : null;
}

/**
 * Normalize line-height to a unitless ratio relative to font-size.
 * Accepts "1.5", "24px" (with fontSize 16 → 1.5), or "normal" (→ null, skipped).
 */
export function normalizeLineHeight(value, fontSizePx) {
  if (value == null) return null;
  const s = String(value).trim().toLowerCase();
  if (s === 'normal') return null;
  // A px string is an absolute height → convert to a ratio. A bare number is
  // already a unitless CSS line-height ratio (e.g. 1.5), so leave it as-is.
  if (s.endsWith('px')) {
    const px = toPx(value);
    if (px != null && fontSizePx) return px / fontSizePx;
    return null;
  }
  const n = parseFloat(s);
  return Number.isFinite(n) ? n : null;
}

/** Normalize a font-family string to its first family, lowercased, unquoted. */
export function normalizeFontFamily(value) {
  if (value == null) return null;
  return String(value)
    .split(',')[0]
    .trim()
    .replace(/^["']|["']$/g, '')
    .toLowerCase();
}

// ---------------------------------------------------------------------------
// Per-element comparison
// ---------------------------------------------------------------------------

function compareProperty(prop, figmaVal, liveVal, cfg) {
  if (COLOR_PROPS.includes(prop)) {
    const f = parseColor(figmaVal);
    const l = parseColor(liveVal);
    if (!f || !l) return { prop, figma: figmaVal, live: liveVal, pass: false, reason: 'unparseable color' };
    const dE = deltaE2000(f, l);
    return {
      prop, figma: figmaVal, live: liveVal,
      pass: dE <= cfg.colorDeltaE,
      delta: `ΔE ${dE.toFixed(2)}`,
    };
  }
  if (PX_PROPS.includes(prop)) {
    const f = toPx(figmaVal);
    const l = toPx(liveVal);
    if (f == null || l == null) return { prop, figma: figmaVal, live: liveVal, pass: false, reason: 'non-numeric' };
    const diff = Math.abs(f - l);
    return { prop, figma: `${f}px`, live: `${l}px`, pass: diff <= cfg.pxTolerance, delta: `${diff.toFixed(1)}px` };
  }
  if (EXACT_PROPS.includes(prop)) {
    if (prop === 'fontFamily') {
      const f = normalizeFontFamily(figmaVal);
      const l = normalizeFontFamily(liveVal);
      return { prop, figma: f, live: l, pass: f === l };
    }
    // fontWeight — numeric exact (map common keywords)
    const map = { normal: 400, bold: 700 };
    const norm = (v) => map[String(v).toLowerCase()] ?? toPx(v);
    const f = norm(figmaVal);
    const l = norm(liveVal);
    return { prop, figma: f, live: l, pass: f === l };
  }
  return { prop, figma: figmaVal, live: liveVal, pass: figmaVal === liveVal };
}

export function compareElement(el, cfg) {
  if (el.status && el.status !== 'ok') {
    return { name: el.name, node: el.node, selector: el.selector, error: el.status, properties: [], pass: false };
  }
  const figma = el.figma || {};
  const live = el.live || {};
  const props = new Set([...Object.keys(figma), ...Object.keys(live)]);
  const fontSizePx = toPx(live.fontSize) ?? toPx(figma.fontSize);

  const properties = [];
  for (const prop of props) {
    if (cfg.skip.includes(prop)) continue;
    if (RATIO_PROPS.includes(prop)) {
      const f = normalizeLineHeight(figma[prop], toPx(figma.fontSize) ?? fontSizePx);
      const l = normalizeLineHeight(live[prop], fontSizePx);
      if (f == null || l == null) continue; // 'normal' / unknown — skip rather than false-fail
      const diff = Math.abs(f - l);
      properties.push({ prop, figma: f.toFixed(2), live: l.toFixed(2), pass: diff <= cfg.lineHeightTolerance, delta: diff.toFixed(3) });
      continue;
    }
    if (!(prop in figma) || !(prop in live)) continue; // only compare what both sides define
    properties.push(compareProperty(prop, figma[prop], live[prop], cfg));
  }
  return {
    name: el.name, node: el.node, selector: el.selector,
    properties,
    pass: properties.every((p) => p.pass),
  };
}

export function compareAll(observations) {
  const cfg = { ...DEFAULT_CONFIG, ...(observations.config || {}) };
  cfg.skip = cfg.skip || [];
  const elements = (observations.elements || []).map((el) => compareElement(el, cfg));
  const total = elements.length;
  const passed = elements.filter((e) => e.pass).length;
  return { config: cfg, elements, summary: { total, passed, failed: total - passed, pass: passed === total } };
}

// ---------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------

async function readInput(arg) {
  if (arg) {
    const { readFile } = await import('node:fs/promises');
    return JSON.parse(await readFile(arg, 'utf8'));
  }
  const chunks = [];
  for await (const c of process.stdin) chunks.push(c);
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

const isMain = import.meta.url === `file://${process.argv[1]}`;
if (isMain) {
  readInput(process.argv[2])
    .then((obs) => {
      const result = compareAll(obs);
      process.stdout.write(JSON.stringify(result, null, 2) + '\n');
    })
    .catch((err) => {
      process.stderr.write(`compare.mjs error: ${err.message}\n`);
      process.exit(2);
    });
}
