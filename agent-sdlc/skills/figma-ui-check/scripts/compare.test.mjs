import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  parseColor, deltaE2000, toPx, normalizeLineHeight, normalizeFontFamily,
  compareElement, compareAll, DEFAULT_CONFIG,
} from './compare.mjs';

const cfg = { ...DEFAULT_CONFIG };

test('parseColor handles hex shorthand, full hex, rgb, and figma fill objects', () => {
  assert.deepEqual(parseColor('#06C'), [0, 102, 204]);
  assert.deepEqual(parseColor('#0066CC'), [0, 102, 204]);
  assert.deepEqual(parseColor('rgb(0, 102, 204)'), [0, 102, 204]);
  assert.deepEqual(parseColor('rgba(0,102,204,0.5)'), [0, 102, 204]);
  assert.deepEqual(parseColor({ r: 0, g: 0.4, b: 0.8 }), [0, 102, 204]);
});

test('deltaE2000 is ~0 for identical colors and large for distinct ones', () => {
  assert.ok(deltaE2000([0, 102, 204], [0, 102, 204]) < 0.01);
  assert.ok(deltaE2000([0, 102, 204], [255, 0, 0]) > 10);
});

test('toPx strips units', () => {
  assert.equal(toPx('16px'), 16);
  assert.equal(toPx(24), 24);
  assert.equal(toPx('1.5'), 1.5);
  assert.equal(toPx('normal'), null);
});

test('normalizeLineHeight converts px to ratio and passes through unitless', () => {
  assert.equal(normalizeLineHeight('24px', 16), 1.5);
  assert.equal(normalizeLineHeight('1.5', 16), 1.5);
  assert.equal(normalizeLineHeight('normal', 16), null);
});

test('normalizeFontFamily takes first family, unquoted and lowercased', () => {
  assert.equal(normalizeFontFamily('"Inter", sans-serif'), 'inter');
  assert.equal(normalizeFontFamily('Inter'), 'inter');
});

test('color within ΔE tolerance passes, beyond fails', () => {
  const el = compareElement({
    name: 'btn', status: 'ok',
    figma: { color: '#0066CC' },
    live: { color: 'rgb(2,103,205)' }, // perceptually within ΔE 2 of #0066CC
  }, cfg);
  assert.equal(el.properties[0].pass, true);

  const el2 = compareElement({
    name: 'btn', status: 'ok',
    figma: { color: '#0066CC' },
    live: { color: '#FF0000' },
  }, cfg);
  assert.equal(el2.properties[0].pass, false);
});

test('±1px boundary: exactly 1px diff passes, 2px fails', () => {
  const pass = compareElement({
    name: 'box', status: 'ok',
    figma: { paddingLeft: 24 }, live: { paddingLeft: '25px' },
  }, cfg);
  assert.equal(pass.properties[0].pass, true);

  const fail = compareElement({
    name: 'box', status: 'ok',
    figma: { paddingLeft: 24 }, live: { paddingLeft: '26px' },
  }, cfg);
  assert.equal(fail.properties[0].pass, false);
});

test('font-family mismatch fails, font-size match passes', () => {
  const el = compareElement({
    name: 'title', status: 'ok',
    figma: { fontFamily: 'Inter', fontSize: 16 },
    live: { fontFamily: 'Arial, sans-serif', fontSize: '16px' },
  }, cfg);
  const byProp = Object.fromEntries(el.properties.map((p) => [p.prop, p.pass]));
  assert.equal(byProp.fontFamily, false);
  assert.equal(byProp.fontSize, true);
});

test('line-height within ±0.05 passes', () => {
  const el = compareElement({
    name: 't', status: 'ok',
    figma: { fontSize: 16, lineHeight: 1.5 },
    live: { fontSize: '16px', lineHeight: '24px' }, // 24/16 = 1.5
  }, cfg);
  const lh = el.properties.find((p) => p.prop === 'lineHeight');
  assert.equal(lh.pass, true);
});

test('skip list omits a property entirely', () => {
  const el = compareElement({
    name: 'x', status: 'ok',
    figma: { letterSpacing: 0 }, live: { letterSpacing: '5px' },
  }, { ...cfg, skip: ['letterSpacing'] });
  assert.equal(el.properties.length, 0);
  assert.equal(el.pass, true);
});

test('error status short-circuits an element to fail', () => {
  const el = compareElement({ name: 'x', status: 'FIGMA_NODE_MISSING' }, cfg);
  assert.equal(el.pass, false);
  assert.equal(el.error, 'FIGMA_NODE_MISSING');
});

test('only properties present on both sides are compared', () => {
  const el = compareElement({
    name: 'x', status: 'ok',
    figma: { color: '#000', width: 100 },
    live: { color: 'rgb(0,0,0)' }, // no width on live
  }, cfg);
  assert.equal(el.properties.length, 1);
  assert.equal(el.properties[0].prop, 'color');
});

test('compareAll summarizes pass/fail across elements', () => {
  const res = compareAll({
    elements: [
      { name: 'ok', status: 'ok', figma: { color: '#000' }, live: { color: '#000' } },
      { name: 'bad', status: 'ok', figma: { color: '#000' }, live: { color: '#fff' } },
    ],
  });
  assert.equal(res.summary.total, 2);
  assert.equal(res.summary.passed, 1);
  assert.equal(res.summary.failed, 1);
  assert.equal(res.summary.pass, false);
});
