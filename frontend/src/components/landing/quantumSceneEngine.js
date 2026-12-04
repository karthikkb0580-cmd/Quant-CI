import * as THREE from "three";

export function createQuantumScene(host, onUnavailable) {
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("webgl2", {
    alpha: true,
    antialias: true,
    powerPreference: "low-power",
  });
  if (!context) return null;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      context,
      alpha: true,
      antialias: true,
    });
  } catch {
    return null;
  }
  renderer.setPixelRatio(
    Math.min(window.devicePixelRatio || 1, window.innerWidth < 700 ? 1 : 1.5),
  );
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.6;
  host.appendChild(canvas);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 60);
  camera.position.set(6, 4.5, 7.7);
  camera.lookAt(0, 0, 0);
  const assembly = new THREE.Group();
  scene.add(assembly);
  const body = new THREE.MeshStandardMaterial({
    color: 0x25232e,
    metalness: 0.78,
    roughness: 0.28,
  });
  const top = new THREE.MeshStandardMaterial({
    color: 0x34303f,
    metalness: 0.68,
    roughness: 0.24,
  });
  const pin = new THREE.MeshStandardMaterial({
    color: 0xb3a3d2,
    metalness: 0.8,
    roughness: 0.3,
  });
  const violet = new THREE.MeshStandardMaterial({
    color: 0x9d71ff,
    emissive: 0x7c3aed,
    emissiveIntensity: 1.8,
    metalness: 0.3,
    roughness: 0.25,
  });
  const cyan = new THREE.MeshStandardMaterial({
    color: 0x37dcf5,
    emissive: 0x12bbd3,
    emissiveIntensity: 1.4,
  });
  const amber = new THREE.MeshStandardMaterial({
    color: 0xffb456,
    emissive: 0xff7b12,
    emissiveIntensity: 1.4,
  });
  const layers = [];
  const makeBox = (parent, width, height, depth, material, x, y, z) => {
    const mesh = new THREE.Mesh(
      new THREE.BoxGeometry(width, height, depth),
      material,
    );
    mesh.position.set(x, y, z);
    parent.add(mesh);
    return mesh;
  };
  for (let layer = 0; layer < 3; layer++) {
    const group = new THREE.Group();
    group.position.y = (layer - 1) * 0.38;
    layers.push(group);
    assembly.add(group);
    const slab = makeBox(
      group,
      2.75,
      0.22,
      2.75,
      layer === 2 ? top : body,
      0,
      0,
      0,
    );
    const outline = new THREE.LineSegments(
      new THREE.EdgesGeometry(slab.geometry),
      new THREE.LineBasicMaterial({
        color: layer === 1 ? 0x22c3e5 : 0x8c62ce,
        transparent: true,
        opacity: 0.55,
      }),
    );
    group.add(outline);
    for (let side = 0; side < 4; side++) {
      const bank = new THREE.Group();
      bank.rotation.y = (side * Math.PI) / 2;
      group.add(bank);
      for (let index = 0; index < 9; index++) {
        makeBox(bank, 0.1, 0.07, 0.32, pin, (index - 4) * 0.25, -0.015, 1.5);
      }
    }
  }
  const crown = new THREE.Group();
  layers[2].add(crown);
  makeBox(crown, 1.65, 0.28, 1.65, body, 0, 0.24, 0);
  makeBox(crown, 1.68, 0.025, 1.68, violet, 0, 0.105, 0);
  const q = new THREE.Mesh(
    new THREE.TorusGeometry(0.38, 0.035, 8, 48, Math.PI * 1.85),
    violet,
  );
  q.rotation.x = -Math.PI / 2;
  q.rotation.z = 0.18;
  q.position.y = 0.39;
  crown.add(q);
  const tail = makeBox(crown, 0.42, 0.035, 0.065, violet, 0.32, 0.395, 0.27);
  tail.rotation.y = -Math.PI / 4;
  const circuits = new THREE.Group();
  circuits.position.y = 0.125;
  layers[2].add(circuits);
  for (let side = 0; side < 4; side++) {
    const bank = new THREE.Group();
    bank.rotation.y = (side * Math.PI) / 2;
    circuits.add(bank);
    for (let index = 0; index < 3; index++) {
      makeBox(
        bank,
        0.025,
        0.012,
        0.27,
        index === 1 ? cyan : violet,
        (index - 1) * 0.38,
        0,
        1.1,
      );
    }
  }
  const orbits = new THREE.Group();
  scene.add(orbits);
  const orbitGroups = [];
  for (let index = 0; index < 2; index++) {
    const group = new THREE.Group();
    group.rotation.set(
      index ? 0.9 : 1.12,
      index ? -0.65 : 0.35,
      index ? 0.75 : -0.3,
    );
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(2.65 + index * 0.2, 0.009, 5, 110),
      new THREE.MeshBasicMaterial({
        color: index ? 0x23cde5 : 0x9563df,
        transparent: true,
        opacity: 0.44,
      }),
    );
    group.add(ring);
    const particle = new THREE.Mesh(
      new THREE.SphereGeometry(0.055, 10, 8),
      index ? cyan : amber,
    );
    group.add(particle);
    orbitGroups.push({ group, particle, radius: 2.65 + index * 0.2 });
    orbits.add(group);
  }
  const particles = [];
  for (let i = 0; i < 8; i++) {
    const particle = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.035, 0),
      i % 3 ? violet : cyan,
    );
    scene.add(particle);
    particles.push(particle);
  }
  const scan = makeBox(
    assembly,
    2.85,
    0.012,
    2.85,
    new THREE.MeshBasicMaterial({
      color: 0xa78bfa,
      transparent: true,
      opacity: 0,
      depthWrite: false,
    }),
    0,
    -0.5,
    0,
  );
  const ambient = new THREE.HemisphereLight(0xe2d6ff, 0x110b20, 3.4);
  const key = new THREE.DirectionalLight(0xf2eaff, 5.5);
  key.position.set(3, 6, 4);
  const rim = new THREE.DirectionalLight(0xa68aff, 5);
  rim.position.set(-4, 2, -3);
  const edge = new THREE.PointLight(0x22d3ee, 22, 12, 2);
  edge.position.set(3, -1, 2);
  scene.add(ambient, key, rim, edge);
  const preference = window.matchMedia("(prefers-reduced-motion: reduce)");
  const finePointer = window.matchMedia("(pointer: fine)");
  let frame = 0;
  let visible = true;
  let disposed = false;
  let progress = 0;
  let targetProgress = 0;
  let pointerX = 0;
  let pointerY = 0;
  let time = 0;
  let last = 0;
  function render(timestamp = 0) {
    frame = 0;
    if (disposed || !visible || document.hidden) return;
    const reduced = preference.matches;
    const dt = last ? Math.min((timestamp - last) / 1000, 0.05) : 0;
    last = timestamp;
    if (!reduced) time += dt;
    progress += ((reduced ? 0 : targetProgress) - progress) * 0.09;
    assembly.rotation.y =
      -0.35 + time * 0.085 + progress * 2.6 + pointerX * 0.16;
    assembly.rotation.x = progress * 0.18 + pointerY * 0.08;
    assembly.position.y = reduced
      ? 0
      : Math.sin(time * 0.8) * 0.08 - progress * 0.2;
    layers.forEach((group, index) => {
      group.position.y = (index - 1) * (0.38 + progress * 0.65);
    });
    violet.emissiveIntensity = 1.25 + progress * 2;
    cyan.emissiveIntensity = 1.1 + progress * 1.8;
    edge.intensity = 22 + progress * 22;
    scan.position.y = -0.65 + progress * 1.7;
    scan.material.opacity = reduced ? 0 : Math.sin(progress * Math.PI) * 0.12;
    orbitGroups.forEach(({ group, particle, radius }, index) => {
      const angle = time * (index ? -0.25 : 0.3) + index * 2 + progress * 3;
      particle.position.set(
        Math.cos(angle) * radius,
        Math.sin(angle) * radius,
        0,
      );
      group.rotation.z = (index ? 0.75 : -0.3) + progress * 0.65;
    });
    particles.forEach((particle, index) => {
      const angle = (index * Math.PI) / 4 + time * 0.1 + progress;
      const radius = 3.1 - progress * 0.6;
      particle.position.set(
        Math.cos(angle) * radius,
        Math.sin(angle * 2 + index) * 0.7,
        Math.sin(angle) * radius,
      );
    });
    host.dataset.scrollProgress = progress.toFixed(3);
    renderer.render(scene, camera);
    if (!reduced) frame = requestAnimationFrame(render);
  }
  function requestRender() {
    if (!frame && visible && !document.hidden && !disposed)
      frame = requestAnimationFrame(render);
  }
  function updateVisibility() {
    const active = visible && !document.hidden && !preference.matches;
    host.dataset.animating = String(active);
    if (!active && frame) {
      cancelAnimationFrame(frame);
      frame = 0;
    }
    last = 0;
    requestRender();
  }
  function scroll() {
    const hero = host.closest(".quantum-hero");
    if (!hero) return;
    const rect = hero.getBoundingClientRect();
    targetProgress = Math.max(
      0,
      Math.min(1, -rect.top / Math.max(rect.height * 0.75, 1)),
    );
    requestRender();
  }
  function resize() {
    const { width, height } = host.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    requestRender();
  }
  function theme() {
    const light = document.documentElement.dataset.theme === "light";
    ambient.intensity = light ? 4 : 3.4;
    renderer.toneMappingExposure = light ? 1.4 : 1.6;
    requestRender();
  }
  function pointer(event) {
    if (!finePointer.matches || preference.matches) return;
    const rect = host.getBoundingClientRect();
    pointerX = (event.clientX - rect.left) / rect.width - 0.5;
    pointerY = (event.clientY - rect.top) / rect.height - 0.5;
    requestRender();
  }
  function leave() {
    pointerX = 0;
    pointerY = 0;
    requestRender();
  }
  function lost(event) {
    event.preventDefault();
    dispose();
    onUnavailable();
  }
  const intersection = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    updateVisibility();
  });
  const sizing = new ResizeObserver(resize);
  const themes = new MutationObserver(theme);
  intersection.observe(host);
  sizing.observe(host);
  themes.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  window.addEventListener("scroll", scroll, { passive: true });
  document.addEventListener("visibilitychange", updateVisibility);
  preference.addEventListener("change", updateVisibility);
  host.addEventListener("pointermove", pointer);
  host.addEventListener("pointerleave", leave);
  canvas.addEventListener("webglcontextlost", lost);
  resize();
  theme();
  scroll();
  updateVisibility();
  function dispose() {
    if (disposed) return;
    disposed = true;
    cancelAnimationFrame(frame);
    intersection.disconnect();
    sizing.disconnect();
    themes.disconnect();
    window.removeEventListener("scroll", scroll);
    document.removeEventListener("visibilitychange", updateVisibility);
    preference.removeEventListener("change", updateVisibility);
    host.removeEventListener("pointermove", pointer);
    host.removeEventListener("pointerleave", leave);
    canvas.removeEventListener("webglcontextlost", lost);
    const geometries = new Set();
    const materials = new Set();
    scene.traverse((object) => {
      if (object.geometry) geometries.add(object.geometry);
      if (object.material)
        for (const material of Array.isArray(object.material)
          ? object.material
          : [object.material])
          materials.add(material);
    });
    geometries.forEach((geometry) => geometry.dispose());
    materials.forEach((material) => material.dispose());
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
  }
  return dispose;
}
