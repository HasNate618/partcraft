import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { validateRenderableGeometry } from './geometry-validation.js';

let sharedOcctPromise = null;
let sharedOcctScript = null;

async function loadOcct() {
  if (!sharedOcctPromise) {
    const script = document.createElement('script');
    sharedOcctScript = script;
    const promise = new Promise((resolve, reject) => {
      script.src = 'https://cdn.jsdelivr.net/npm/occt-import-js@0.0.23/dist/occt-import-js.js';
      script.onload = () => {
        if (typeof window.occtimportjs !== 'function') {
          reject(new Error('OpenCascade loader did not initialize.'));
          return;
        }
        window.occtimportjs({
          locateFile: () =>
            'https://cdn.jsdelivr.net/npm/occt-import-js@0.0.23/dist/occt-import-js.wasm',
        }).then(resolve).catch(reject);
      };
      script.onerror = () => reject(new Error('Could not download the OpenCascade WASM loader.'));
      document.head.appendChild(script);
    });
    sharedOcctPromise = promise;
    promise.catch(() => {
      if (sharedOcctPromise !== promise) return;
      sharedOcctPromise = null;
      script.remove();
      if (sharedOcctScript === script) sharedOcctScript = null;
    });
  }
  return sharedOcctPromise;
}

export function createCadViewer(container, { onStatus = () => {} } = {}) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#191D22');

  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 10000);
  camera.up.set(0, 0, 1);

  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = false;
  renderer.domElement.setAttribute('aria-label', '3D CAD viewport');
  container.prepend(renderer.domElement);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.screenSpacePanning = true;

  scene.add(new THREE.HemisphereLight(0xE7ECF2, 0x30363E, 2.0));
  const keyLight = new THREE.DirectionalLight(0xFFFFFF, 2.4);
  keyLight.position.set(-120, -180, 260);
  scene.add(keyLight);
  const fillLight = new THREE.DirectionalLight(0xB9C4D2, 1.1);
  fillLight.position.set(180, 120, 80);
  scene.add(fillLight);

  let model = null;
  let grid = null;
  let axes = null;
  let gridVisible = true;
  let axesVisible = true;
  let edgesVisible = true;
  let currentMode = 'shaded';
  let modelBox = new THREE.Box3();
  let stats = null;
  let animationFrame = 0;
  let loadGeneration = 0;
  let disposed = false;

  const clayColor = new THREE.Color('#AAB1BA');
  const edgeMaterial = new THREE.LineBasicMaterial({
    color: 0x3B424B,
    transparent: true,
    opacity: 0.42,
  });

  function clearModel() {
    if (!model) return;
    scene.remove(model);
    model.traverse((object) => {
      object.geometry?.dispose();
      if (Array.isArray(object.material)) {
        object.material.forEach((material) => material.dispose());
      } else {
        object.material?.dispose();
      }
    });
    model = null;
    stats = null;
  }

  function makeGrid(size) {
    if (grid) {
      scene.remove(grid);
      grid.geometry.dispose();
      grid.material.dispose();
    }
    grid = new THREE.GridHelper(Math.max(size * 3, 10), 24, 0x3A4048, 0x252930);
    grid.rotation.x = Math.PI / 2;
    grid.position.z = modelBox.min.z - size * 0.025;
    grid.visible = gridVisible;
    scene.add(grid);
  }

  function makeAxes(size) {
    if (axes) {
      scene.remove(axes);
      axes.geometry.dispose();
      axes.material.dispose();
    }
    axes = new THREE.AxesHelper(Math.max(size * 0.28, 1));
    axes.position.z = modelBox.min.z;
    axes.visible = axesVisible;
    scene.add(axes);
  }

  function assertActiveLoad(generation) {
    if (disposed || generation !== loadGeneration) {
      throw new DOMException('The load was superseded or the viewer was disposed.', 'AbortError');
    }
  }

  function validateGeometry(geometry) {
    const positions = geometry.getAttribute('position');
    const indices = geometry.getIndex();
    const validation = validateRenderableGeometry(positions?.array, indices?.array);
    geometry.boundingBox = new THREE.Box3(
      new THREE.Vector3(...validation.bounds.min),
      new THREE.Vector3(...validation.bounds.max),
    );
    geometry.boundingSphere = geometry.boundingBox.getBoundingSphere(new THREE.Sphere());
    return validation;
  }

  function renderableModelBox() {
    model.updateMatrixWorld(true);
    const box = new THREE.Box3();
    model.traverse((object) => {
      if (object.isMesh) box.union(object.geometry.boundingBox);
    });
    return box;
  }

  function validateModel(meshCount, triangleCount) {
    if (meshCount < 1 || triangleCount < 1) {
      throw new Error('The model contains no renderable meshes or triangles.');
    }
    modelBox = renderableModelBox();
    const size = modelBox.getSize(new THREE.Vector3());
    const bounds = [...modelBox.min.toArray(), ...modelBox.max.toArray(), ...size.toArray()];
    if (modelBox.isEmpty() || bounds.some((value) => !Number.isFinite(value))) {
      throw new Error('The model has empty or non-finite bounds.');
    }
    if (size.x <= 0 && size.y <= 0 && size.z <= 0) {
      throw new Error('The model has degenerate bounds.');
    }
  }

  function addMesh(geometry, color = clayColor) {
    const validation = validateGeometry(geometry);
    if (!geometry.getAttribute('normal')) geometry.computeVertexNormals();

    const material = new THREE.MeshStandardMaterial({
      color,
      roughness: 0.72,
      metalness: 0.08,
      side: THREE.DoubleSide,
      wireframe: currentMode === 'wireframe',
    });
    const mesh = new THREE.Mesh(geometry, material);
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(geometry, 24),
      edgeMaterial.clone(),
    );
    edges.visible = edgesVisible && currentMode !== 'wireframe';
    edges.renderOrder = 2;
    mesh.add(edges);
    mesh.userData.edges = edges;
    model.add(mesh);
    return validation;
  }

  function normalizeModel() {
    modelBox = renderableModelBox();
    const size = modelBox.getSize(new THREE.Vector3());
    const maxSize = Math.max(size.x, size.y, size.z) || 1;
    makeGrid(maxSize);
    makeAxes(maxSize);
    fit();
  }

  function fit() {
    if (!model || modelBox.isEmpty()) return;
    const dampingEnabled = controls.enableDamping;
    controls.enableDamping = false;
    controls.update();
    const center = modelBox.getCenter(new THREE.Vector3());
    const size = modelBox.getSize(new THREE.Vector3());
    const verticalFov = THREE.MathUtils.degToRad(camera.fov);
    const horizontalFov = 2 * Math.atan(Math.tan(verticalFov / 2) * camera.aspect);
    const limitingFov = Math.min(verticalFov, horizontalFov);
    const boundingRadius = size.length() / 2;
    const distance = (boundingRadius / Math.sin(limitingFov / 2)) * 1.55;
    const direction = new THREE.Vector3(1.15, -1.45, 1.05).normalize();
    camera.position.copy(center).addScaledVector(direction, distance);
    camera.near = Math.max(distance / 500, 0.001);
    camera.far = Math.max(distance * 100, 1000);
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.update();
    controls.enableDamping = dampingEnabled;
  }

  function zoom(factor) {
    if (!model) return;
    const offset = camera.position.clone().sub(controls.target);
    camera.position.copy(controls.target).add(offset.multiplyScalar(factor));
    controls.update();
  }

  function setMode(mode) {
    if (mode !== 'shaded' && mode !== 'wireframe') {
      throw new Error(`Unknown viewer mode: ${mode}`);
    }
    currentMode = mode;
    model?.traverse((object) => {
      if (object.isMesh) object.material.wireframe = mode === 'wireframe';
      if (object.userData.edges) {
        object.userData.edges.visible = edgesVisible && mode !== 'wireframe';
      }
    });
  }

  function setGridVisible(visible) {
    gridVisible = Boolean(visible);
    if (grid) grid.visible = gridVisible;
  }

  function setAxesVisible(visible) {
    axesVisible = Boolean(visible);
    if (axes) axes.visible = axesVisible;
  }

  function setEdgesVisible(visible) {
    edgesVisible = Boolean(visible);
    model?.traverse((object) => {
      if (object.userData.edges) {
        object.userData.edges.visible = edgesVisible && currentMode !== 'wireframe';
      }
    });
  }

  async function parseStep(buffer, generation) {
    assertActiveLoad(generation);
    onStatus('Loading OpenCascade WASM…');
    const occt = await loadOcct();
    assertActiveLoad(generation);
    onStatus('Tessellating STEP geometry…');
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    assertActiveLoad(generation);
    const result = occt.ReadStepFile(new Uint8Array(buffer), {
      linearUnit: 'millimeter',
      linearDeflectionType: 'bounding_box_ratio',
      linearDeflection: 0.001,
      angularDeflection: 0.45,
    });
    if (!result?.success || !result.meshes?.length) {
      throw new Error('OpenCascade could not read this STEP file or found no renderable meshes.');
    }

    clearModel();
    model = new THREE.Group();
    model.name = 'STEP model';
    scene.add(model);

    let meshCount = 0;
    let triangleCount = 0;
    let faceCount = 0;
    try {
      for (const source of result.meshes) {
        const positions = source.attributes?.position?.array;
        if (!positions?.length) continue;
        const indices = source.index?.array ?? source.attributes?.index?.array;
        const sourceGeometry = validateRenderableGeometry(positions, indices);
        const geometry = new THREE.BufferGeometry();
        const completeVertexCount = indices == null
          ? sourceGeometry.completeTriangleCount * 9
          : positions.length;
        const completeIndexCount = indices == null ? 0 : sourceGeometry.completeTriangleCount * 3;
        geometry.setAttribute(
          'position',
          new THREE.Float32BufferAttribute(positions.slice(0, completeVertexCount), 3),
        );
        const normals = source.attributes?.normal?.array;
        if (normals?.length) {
          geometry.setAttribute(
            'normal',
            new THREE.Float32BufferAttribute(normals.slice(0, completeVertexCount), 3),
          );
        }
        if (indices?.length) {
          geometry.setIndex(Array.from(indices.slice(0, completeIndexCount)));
        }
        const validation = addMesh(geometry);
        meshCount += 1;
        triangleCount += validation.triangleCount;
        faceCount += source.brep_faces?.length ?? 0;
      }
      assertActiveLoad(generation);
      validateModel(meshCount, triangleCount);
      normalizeModel();
    } catch (error) {
      clearModel();
      throw error;
    }
    return { meshCount, triangleCount, faceCount };
  }

  function parseStl(buffer) {
    const geometry = new STLLoader().parse(buffer);
    if (!geometry.getAttribute('position')?.count) {
      throw new Error('The STL file contains no triangles.');
    }
    clearModel();
    model = new THREE.Group();
    model.name = 'STL model';
    scene.add(model);
    let validation;
    try {
      validation = addMesh(geometry);
      validateModel(1, validation.triangleCount);
      normalizeModel();
    } catch (error) {
      clearModel();
      throw error;
    }
    return {
      meshCount: 1,
      triangleCount: validation.triangleCount,
      faceCount: null,
    };
  }

  async function loadBuffer(buffer, extension, generation) {
    assertActiveLoad(generation);
    const started = performance.now();
    const result = extension === 'stl'
      ? parseStl(buffer)
      : await parseStep(buffer, generation);
    assertActiveLoad(generation);
    const size = modelBox.getSize(new THREE.Vector3());
    stats = { ...result, size, parseMs: performance.now() - started };
    onStatus('Ready to inspect');
    return stats;
  }

  async function loadStep(url) {
    const generation = ++loadGeneration;
    assertActiveLoad(generation);
    const response = await fetch(url);
    assertActiveLoad(generation);
    if (!response.ok) throw new Error(`STEP request failed: ${response.status}`);
    const buffer = await response.arrayBuffer();
    assertActiveLoad(generation);
    return loadBuffer(buffer, 'step', generation);
  }

  async function loadStl(url) {
    const generation = ++loadGeneration;
    assertActiveLoad(generation);
    const response = await fetch(url);
    assertActiveLoad(generation);
    if (!response.ok) throw new Error(`STL request failed: ${response.status}`);
    const buffer = await response.arrayBuffer();
    assertActiveLoad(generation);
    return loadBuffer(buffer, 'stl', generation);
  }

  async function loadFile(file) {
    const generation = ++loadGeneration;
    assertActiveLoad(generation);
    const extension = file.name.split('.').pop()?.toLowerCase();
    if (!['step', 'stp', 'stl'].includes(extension)) {
      throw new Error('Unsupported file. Choose a .step, .stp, or .stl file.');
    }
    const buffer = await file.arrayBuffer();
    assertActiveLoad(generation);
    return loadBuffer(buffer, extension === 'stl' ? 'stl' : 'step', generation);
  }

  function screenshot() {
    renderer.render(scene, camera);
    return renderer.domElement.toDataURL('image/png');
  }

  function resize() {
    const width = container.clientWidth;
    const height = container.clientHeight;
    if (!width || !height) return;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }

  const resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(container);
  resize();

  function animate() {
    if (disposed) return;
    animationFrame = requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
  }
  animate();

  return {
    loadStep,
    loadStl,
    clear() {
      // Invalidate any in-flight load so a pending STEP/STL cannot resurrect the old
      // model after the caller has moved on to a new part.
      loadGeneration += 1;
      clearModel();
    },
    loadFile,
    fit,
    zoom,
    setMode,
    setGridVisible,
    setAxesVisible,
    setEdgesVisible,
    screenshot,
    getStats: () => stats,
    dispose() {
      disposed = true;
      loadGeneration += 1;
      stats = null;
      cancelAnimationFrame(animationFrame);
      resizeObserver.disconnect();
      controls.dispose();
      clearModel();
      if (grid) {
        grid.geometry.dispose();
        grid.material.dispose();
      }
      if (axes) {
        axes.geometry.dispose();
        axes.material.dispose();
      }
      edgeMaterial.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
