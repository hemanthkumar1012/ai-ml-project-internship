/* Orthographic diorama. Geometry and materials are shared across blocks. */
export function district(host, select) {
  const T = window.THREE,
    scene = new T.Scene(),
    camera = new T.OrthographicCamera(-12, 12, 9, -9, 0.1, 110);
  const renderer = new T.WebGLRenderer({
    antialias: true,
    alpha: true,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  host.prepend(renderer.domElement);
  scene.add(new T.HemisphereLight(0xfffaff, 0xc2b4f3, 2.12));
  const sun = new T.DirectionalLight(0xffeed5, 2.05);
  sun.position.set(-9, 19, 8);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -15,
    right: 15,
    top: 14,
    bottom: -14,
    near: 1,
    far: 55,
  });
  sun.shadow.mapSize.set(1536, 1536);
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.025;
  scene.add(sun);
  const cube = new T.BoxGeometry(),
    round = new T.CylinderGeometry(0.5, 0.5, 1, 20);
  const treeTop = new T.DodecahedronGeometry(0.55),
    pyramid = new T.ConeGeometry(0.73, 1, 4);
  pyramid.rotateY(Math.PI / 4);
  const groups = new Map(),
    dummy = new T.Object3D();
  function shape(x, y, z, w, h, d, color, geo = cube, rot = 0) {
    dummy.position.set(x, y, z);
    dummy.scale.set(w, h, d);
    dummy.rotation.y = rot;
    dummy.updateMatrix();
    if (!groups.has(geo)) groups.set(geo, []);
    groups.get(geo).push([dummy.matrix.clone(), new T.Color(color)]);
  }
  const grass = 0x98d5a5,
    pavement = 0xe8e3d9,
    slate = 0x495374,
    glass = 0x416181;
  shape(0, -0.58, 0, 20, 0.86, 15, 0x7466ac);
  shape(0, -0.18, 0, 20, 0.35, 15, slate);
  for (let x = -9.7; x < 10; x += 0.72)
    for (let z of [-2.5, 2.5]) shape(x, 0.012, z, 0.36, 0.017, 0.048, 0xfff5cc);
  for (let z = -7; z < 7.5; z += 0.72)
    for (let x of [-5, 0, 5]) shape(x, 0.014, z, 0.045, 0.018, 0.31, 0xfaf5ed);
  function tree(x, z, n) {
    shape(x, 0.52, z, 0.14, 0.92, 0.14, 0x925f47);
    shape(
      x,
      1.05,
      z,
      0.83,
      1.27,
      0.83,
      [0x38967e, 0x609e57, 0x47b692, 0x82be55][n % 4],
      treeTop,
      n,
    );
  }
  const pins = [],
    plots = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, -1, -2];
  for (let n = 0; n < 12; n++) {
    let x = ((n % 4) - 1.5) * 5,
      z = (Math.floor(n / 4) - 1) * 5;
    shape(x, 0.07, z, 3.98, 0.16, 3.96, pavement);
    shape(x, 0.17, z, 3.46, 0.08, 3.45, grass);
    tree(x - 1.43, z + 0.94, n);
    tree(x + 1.43, z - 1.23, n + 1);
    for (let j = 0; j < 4; j++)
      shape(
        x + 0.61 + j * 0.28,
        0.35,
        z + 1.47,
        0.37,
        0.38,
        0.4,
        0x47a57c,
        treeTop,
        j,
      );
    if (n === 10) {
      for (let r of [2.6, 2.1, 1.2])
        shape(
          x,
          0.72 - r * 0.135,
          z,
          r,
          0.32,
          r,
          r === 2.1 ? 0x49cbea : 0xfff6e6,
          round,
        );
      shape(x, 0.97, z, 0.65, 0.77, 0.65, 0x67d6ee, round);
      tree(x - 1.35, z - 1.25, 7);
      continue;
    }
    const h = n === 11 ? 1.36 : [1.48, 1.95, 1.35][n % 3],
      roof = [0x9363da, 0x5174bb, 0xed8259, 0x425677, 0xeb9661, 0x945bd3][
        n % 6
      ];
    shape(x, 0.23, z + 1.26, 0.71, 0.055, 0.96, pavement);
    shape(
      x,
      0.21 + h / 2,
      z,
      2.32,
      h,
      1.95,
      [0xfff7e9, 0xfbe3cb, 0xfffafa][n % 3],
    );
    if (n === 11) {
      shape(x, 1.67, z, 2.66, 0.23, 2.26, 0x6754d3);
      shape(x, 0.78, z + 0.985, 1.89, 1.1, 0.045, slate);
      for (let k = 0; k < 5; k++)
        shape(x, 0.37 + k * 0.19, z + 1, 1.78, 0.14, 0.04, 0xa8aece);
      continue;
    }
    shape(x, h + 0.24, z, 2.67, 0.15, 2.27, roof);
    shape(x, h + 0.69, z, 2.66, 0.87, 2.27, roof, pyramid);
    shape(x + 0.74, h + 0.78, z - 0.32, 0.34, 0.98, 0.38, 0xffeed5);
    shape(x, 0.71, z + 0.99, 0.5, 1, 0.07, slate);
    shape(x, 1.32, z + 1.12, 0.81, 0.09, 0.51, roof);
    for (let side of [-1, 1]) {
      shape(x + side * 0.73, 0.97, z + 1, 0.49, 0.61, 0.05, glass);
      shape(x + side * 0.73, 0.97, z + 1.04, 0.05, 0.61, 0.035, pavement);
      shape(x + side * 0.73, 0.64, z + 1.056, 0.61, 0.09, 0.14, pavement);
      shape(x + 1.17, 1.05, z + side * 0.45, 0.05, 0.58, 0.51, glass);
    }
    const pin = document.createElement("button");
    pin.className = "pin";
    pin.textContent = "V" + String(n + 1).padStart(2, "0");
    pin.onclick = () => select(n);
    pin.setAttribute("aria-label", "Inspect " + pin.textContent);
    host.append(pin);
    pins.push([pin, new T.Vector3(x, h + 1.5, z)]);
  }
  for (const [geo, batch] of groups) {
    const m = new T.InstancedMesh(
      geo,
      new T.MeshStandardMaterial({ roughness: 0.85, flatShading: true }),
      batch.length,
    );
    batch.forEach(([matrix, color], i) => {
      m.setMatrixAt(i, matrix);
      m.setColorAt(i, color);
    });
    m.castShadow = m.receiveShadow = true;
    scene.add(m);
  }
  const cars = [0xffb446, 0xf5f6ff, 0x9b8bff].map((color) => {
    const group = new T.Group();
    function part(x, y, z, w, h, d, c) {
      const mesh = new T.Mesh(cube, new T.MeshStandardMaterial({ color: c }));
      mesh.position.set(x, y, z);
      mesh.scale.set(w, h, d);
      mesh.castShadow = true;
      group.add(mesh);
    }
    part(0, 0.29, 0, 1.07, 0.32, 0.52, color);
    part(-0.04, 0.52, 0, 0.67, 0.24, 0.46, slate);
    part(-0.04, 0.66, 0, 0.71, 0.055, 0.47, color);
    for (const side of [-1, 1])
      for (const offset of [-1, 1])
        part(side * 0.33, 0.15, offset * 0.25, 0.22, 0.22, 0.09, 0x212340);
    scene.add(group);
    return group;
  });
  let angle = 0.52,
    zoom = 1,
    moving = !matchMedia("(prefers-reduced-motion: reduce)").matches,
    frame,
    then = 0,
    elapsed = 0;
  function render() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    const span = Math.max(26, (19 * w) / h) / zoom;
    Object.assign(camera, {
      left: -span / 2,
      right: span / 2,
      top: (span * h) / w / 2,
      bottom: (-span * h) / w / 2,
    });
    camera.position.set(31 * Math.sin(angle), 25, 31 * Math.cos(angle));
    camera.lookAt(0, 0.75, 0);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    pins.forEach(([pin, v]) => {
      const q = v.clone().project(camera);
      pin.style.left = (q.x + 1) * 50 + "%";
      pin.style.top = (1 - q.y) * 50 + "%";
    });
    cars[0].position.set(((elapsed * 1.3 + 4) % 18.8) - 9.4, 0, 2.71);
    cars[1].position.set(9.4 - ((elapsed * 1.58 + 2) % 18.8), 0, -2.72);
    cars[2].position.set(5.2, 0, ((elapsed * 0.95 + 3) % 13.7) - 6.85);
    cars[2].rotation.y = -Math.PI / 2;
    renderer.render(scene, camera);
  }
  function loop(now) {
    if (now - then > 50 && !document.hidden) {
      elapsed += Math.min(0.15, (now - then) / 1000);
      then = now;
      render();
    }
    if (moving) frame = requestAnimationFrame(loop);
  }
  const resize = new ResizeObserver(() => {
    renderer.setSize(host.clientWidth, host.clientHeight);
    render();
  });
  resize.observe(host);
  let start;
  const canvas = renderer.domElement;
  canvas.onpointerdown = (e) => {
    start = [e.clientX, angle];
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (start) {
      angle = start[1] + (e.clientX - start[0]) * 0.008;
      render();
    }
  };
  canvas.onlostpointercapture = () => (start = null);
  if (moving) frame = requestAnimationFrame(loop);
  return {
    moving: () => moving,
    control(k) {
      if (k === "motion") {
        moving = !moving;
        cancelAnimationFrame(frame);
        if (moving) frame = requestAnimationFrame(loop);
      }
      if (k === "reset") {
        zoom = 1;
        angle = 0.52;
      }
      if (k === "turn") angle += Math.PI / 2;
      if (k === "in" || k === "out")
        zoom = Math.max(
          0.75,
          Math.min(1.45, zoom + (k === "in" ? 0.12 : -0.12)),
        );
      render();
    },
    destroy() {
      resize.disconnect();
      moving = false;
      cancelAnimationFrame(frame);
      scene.traverse((o) => {
        o.geometry?.dispose();
        o.material?.dispose();
        o.dispose?.();
      });
      renderer.dispose();
      renderer.forceContextLoss();
    },
  };
}
