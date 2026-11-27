import assert from 'node:assert/strict';
import test from 'node:test';

import { validateRenderableGeometry } from './geometry-validation.js';

const TRIANGLE = [
  0, 0, 0,
  10, 0, 0,
  0, 10, 0,
];

function binaryStl(triangles) {
  const buffer = Buffer.alloc(84 + triangles.length * 50);
  buffer.writeUInt32LE(triangles.length, 80);
  triangles.forEach((triangle, index) => {
    const offset = 84 + index * 50;
    for (let vertex = 0; vertex < 3; vertex += 1) {
      triangle.slice(vertex * 3, vertex * 3 + 3).forEach((value, axis) => {
        buffer.writeFloatLE(value, offset + 12 + vertex * 12 + axis * 4);
      });
    }
  });
  return buffer;
}

test('counts only complete non-zero-area triangles', () => {
  const positions = [
    ...TRIANGLE,
    20, 0, 0,
    20, 10, 0,
    30, 0, 0,
    0, 0, 0,
    1, 0, 0,
    2, 0, 0,
    999, 999, 999,
    999, 999, 999,
  ];
  const result = validateRenderableGeometry(positions);
  assert.equal(result.triangleCount, 2);
  assert.equal(result.completeTriangleCount, 3);
  assert.deepEqual(result.bounds, {
    min: [0, 0, 0],
    max: [30, 10, 0],
    size: [30, 10, 0],
  });
});

test('accepts a planar binary STL triangle', () => {
  const stl = binaryStl([TRIANGLE]);
  assert.equal(stl.readUInt32LE(80), 1);
  const positions = [];
  for (let offset = 96; offset < stl.length - 2; offset += 4) {
    positions.push(stl.readFloatLE(offset));
  }
  const result = validateRenderableGeometry(positions);
  assert.equal(result.triangleCount, 1);
  assert.deepEqual(result.bounds.size, [10, 10, 0]);
});

test('uses only vertices referenced by non-degenerate indexed triangles for bounds', () => {
  const positions = [...TRIANGLE, 2, 0, 0, 0, 0, 0, 1, 0, 0];
  const result = validateRenderableGeometry(positions, [0, 1, 2, 3, 4, 5]);
  assert.equal(result.triangleCount, 1);
  assert.deepEqual(result.bounds, {
    min: [0, 0, 0],
    max: [10, 10, 0],
    size: [10, 10, 0],
  });
});

test('ignores incomplete trailing triangles but validates all supplied indices', () => {
  const result = validateRenderableGeometry([...TRIANGLE, 999, 999, 999], [0, 1, 2, 0]);
  assert.equal(result.triangleCount, 1);
  assert.deepEqual(result.bounds.size, [10, 10, 0]);

  for (const indices of [[0, 1, 2, 3], [0, 1, 2, -1], [0, 1, 2, 1.5], [0, 1, 2, NaN]]) {
    assert.throws(() => validateRenderableGeometry(TRIANGLE, indices), /invalid triangle index/);
  }
});

test('rejects missing, all-degenerate, and collinear geometry', () => {
  assert.throws(() => validateRenderableGeometry([]), /no renderable triangles/);
  assert.throws(() => validateRenderableGeometry(TRIANGLE, []), /no renderable triangles/);
  assert.throws(
    () => validateRenderableGeometry([0, 0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0]),
    /no complete non-zero-area triangles/,
  );
  assert.throws(
    () => validateRenderableGeometry([0, 0, 0, 1, 0, 0, 2, 0, 0]),
    /no complete non-zero-area triangles/,
  );
});

test('rejects out-of-range and non-integer indices before conversion', () => {
  for (const index of [3, -1, 0.5, NaN, Infinity, '1']) {
    assert.throws(
      () => validateRenderableGeometry(TRIANGLE, [0, 1, index]),
      /invalid triangle index/,
    );
  }
});

test('rejects non-finite coordinates, including unused vertices', () => {
  for (const value of [NaN, Infinity, -Infinity]) {
    assert.throws(
      () => validateRenderableGeometry([...TRIANGLE, value, 0, 0]),
      /non-finite vertex coordinates/,
    );
  }
});

test('rejects triangle math and bounds that overflow', () => {
  assert.throws(
    () => validateRenderableGeometry([-1e308, 0, 0, 1e308, 0, 0, 0, 1e308, 0]),
    /overflow rendering math/,
  );
});
