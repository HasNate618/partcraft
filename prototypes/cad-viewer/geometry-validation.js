function finiteVector(value, length, label) {
  if (!Array.isArray(value) || value.length !== length || value.some((entry) => !Number.isFinite(entry))) {
    throw new Error(`${label} must contain ${length} finite numbers.`);
  }
  return value;
}

/**
 * Validate complete triangles and return bounds from vertices used by non-zero-area triangles.
 * Unused vertices and incomplete trailing triangles do not make geometry renderable.
 */
export function validateRenderableGeometry(positions, indices = null) {
  if (!positions || !Number.isInteger(positions.length) || positions.length < 9) {
    throw new Error('The model contains no renderable triangles.');
  }
  for (let offset = 0; offset < positions.length; offset += 1) {
    if (!Number.isFinite(positions[offset])) {
      throw new Error('The model contains non-finite vertex coordinates.');
    }
  }

  const vertexCount = Math.floor(positions.length / 3);
  if (indices != null) {
    if (!Number.isInteger(indices.length) || indices.length < 3) {
      throw new Error('The model contains no renderable triangles.');
    }
    for (const index of indices) {
      if (!Number.isInteger(index) || index < 0 || index >= vertexCount) {
        throw new Error('The model contains an invalid triangle index.');
      }
    }
  }

  const completeTriangleCount = Math.floor((indices?.length ?? positions.length) /
    (indices == null ? 9 : 3));
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];
  let triangleCount = 0;

  for (let triangle = 0; triangle < completeTriangleCount; triangle += 1) {
    const vertexIndices = [0, 1, 2].map((corner) => indices == null
      ? triangle * 3 + corner
      : indices[triangle * 3 + corner]);
    const points = vertexIndices.map((index) => {
      const offset = index * 3;
      return [positions[offset], positions[offset + 1], positions[offset + 2]];
    });
    const [a, b, c] = points;
    const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const ac = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const cross = [
      ab[1] * ac[2] - ab[2] * ac[1],
      ab[2] * ac[0] - ab[0] * ac[2],
      ab[0] * ac[1] - ab[1] * ac[0],
    ];
    if (cross.some((value) => !Number.isFinite(value))) {
      throw new Error('The model contains triangle coordinates that overflow rendering math.');
    }
    if (cross.every((value) => value === 0)) continue;

    triangleCount += 1;
    for (const point of points) {
      for (let axis = 0; axis < 3; axis += 1) {
        min[axis] = Math.min(min[axis], point[axis]);
        max[axis] = Math.max(max[axis], point[axis]);
      }
    }
  }

  if (triangleCount === 0) {
    throw new Error('The model contains no complete non-zero-area triangles.');
  }
  const size = finiteVector(max.map((value, axis) => value - min[axis]), 3, 'Geometry bounds');
  if (!size.some((value) => value > 0)) {
    throw new Error('The model has degenerate bounds.');
  }

  return {
    triangleCount,
    completeTriangleCount,
    bounds: {
      min: finiteVector(min, 3, 'Geometry minimum bounds'),
      max: finiteVector(max, 3, 'Geometry maximum bounds'),
      size,
    },
  };
}
