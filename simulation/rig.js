import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const pi = Math.PI;
function canvas(w, h) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  return c.getContext("2d");
}
function texture(c) {
  const m = new T.CanvasTexture(c.canvas);
  m.wrapS = m.wrapT = T.RepeatWrapping;
  m.colorSpace = T.SRGBColorSpace;
  m.anisotropy = 4;
  return m;
}
function surfaces() {
  let seed = 42;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const wood = canvas(1024, 512),
    yarn = canvas(512, 512);
  wood.fillStyle = "#ddb17b";
  wood.fillRect(0, 0, 1024, 512);
  for (let i = -12; i < 525; i += 0.45) {
    wood.strokeStyle =
      rnd() < 0.55
        ? "rgba(118,56,13," + rnd() * 0.34 + ")"
        : "rgba(255,250,212," + rnd() * 0.5 + ")";
    wood.lineWidth = rnd() * 2;
    wood.beginPath();
    for (let j = 0; j <= 1024; j += 8)
      wood.lineTo(
        j,
        i +
          5 * Math.sin(i * 0.03 + (j * pi) / 512) +
          2 * Math.sin(i * 0.12 + (j * pi) / 128) +
          rnd() * 0.8,
      );
    wood.stroke();
  }
  yarn.fillStyle = "#ac9978";
  yarn.fillRect(0, 0, 512, 512);
  yarn.lineCap = "round";
  for (let i = -16; i < 528; i += 16)
    for (let j = -16; j < 528; j += 16) {
      const x = i + rnd() * 2,
        y = j + rnd() * 2;
      for (const sign of [-1, 1]) {
        yarn.beginPath();
        yarn.moveTo(x, y + 8);
        yarn.bezierCurveTo(x, y, x + sign * 8, y, x + sign * 6, y - 9);
        for (const [w, c] of [
          [9, "#caba9b"],
          [7, "#e9dec6"],
          [4, "#fcf4e3"],
        ]) {
          yarn.lineWidth = w;
          yarn.strokeStyle = c;
          yarn.stroke();
        }
      }
    }
  for (let i = 0; i < 40000; i++) {
    yarn.fillStyle = rnd() < 0.5 ? "#fff6" : "#7542";
    yarn.fillRect(512 * rnd(), 512 * rnd(), 1, rnd() * 5);
  }
  return [texture(wood), texture(yarn)];
}

export function rig(container, onAdd, onDrag, notify) {
  const renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.16;
  const c = renderer.domElement;
  c.style.cssText = "display:block;width:100%;height:100%;touch-action:none";
  const label = document.createElement("span");
  label.style.cssText =
    "position:absolute;bottom:12px;left:12px;background:#10161de6;color:#e8ebef;padding:5px 9px;font:12px system-ui;pointer-events:none;display:none";
  container.append(c, label);
  const scene = new T.Scene(),
    cam = new T.PerspectiveCamera(34, 1, 1, 6000);
  scene.background = new T.Color(0x242b32);
  scene.fog = new T.Fog(0x242b32, 900, 2100);
  const env = new T.PMREMGenerator(renderer),
    room = new RoomEnvironment();
  scene.environment = env.fromScene(room, 0.04).texture;
  scene.environmentIntensity = 0.42;
  room.dispose();
  env.dispose();
  const grid = new T.GridHelper(3200, 128, 0x48535d, 0x343e47);
  grid.position.y = -0.5;
  scene.add(grid);
  const floor = new T.Mesh(
    new T.PlaneGeometry(3000, 3000),
    new T.ShadowMaterial({ opacity: 0.45 }),
  );
  floor.rotation.x = -pi / 2;
  floor.receiveShadow = true;
  scene.add(floor);
  scene.add(new T.HemisphereLight(0xfff8ef, 0xb8cded, 0.85));
  const sun = new T.DirectionalLight(0xfff3da, 2);
  sun.position.set(270, 620, 280);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -470,
    right: 470,
    top: 470,
    bottom: -470,
    near: 10,
    far: 1600,
  });
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.normalBias = 0.7;
  sun.shadow.bias = -0.0001;
  scene.add(sun);
  const orbit = new OrbitControls(cam, c);
  orbit.minDistance = 18;
  orbit.maxDistance = 2600;
  const root = new T.Group();
  scene.add(root);
  const [grain, knit] = surfaces();
  const mask = canvas(2048, 1024),
    ink = canvas(2048, 1024);
  const holes = texture(mask),
    marks = texture(ink);
  holes.colorSpace = T.NoColorSpace;
  const make = (color, roughness = 0.58, metalness = 0, props = {}) =>
    new T.MeshStandardMaterial({ color, roughness, metalness, ...props });
  const pine = make(0xffeed4, 0.73, 0, {
    map: grain,
    bumpMap: grain,
    bumpScale: 0.28,
  });
  const black = make(0x12171b),
    metal = make(0xc1ccd4, 0.29, 0.83),
    pvc = make(0xf0f2f2, 0.35);
  const pcb = make(0x094b39),
    gold = make(0xe7ac44, 0.35, 0.6),
    glass = make(0x102c48, 0.08, 0.65);
  const fabric = make(0xffffff, 0.96, 0, {
    map: knit,
    bumpMap: knit,
    bumpScale: 0.3,
    side: T.DoubleSide,
    alphaMap: holes,
    alphaTest: 0.4,
  });
  const stain = make(0xffffff, 0.86, 0, {
    map: marks,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    side: T.DoubleSide,
  });
  const rollTexture = knit.clone();
  rollTexture.repeat.set(10, 9);
  const spool = make(0xfff5df, 0.9, 0, {
    map: rollTexture,
    bumpMap: rollTexture,
    bumpScale: 0.3,
  });
  const led = make(0xfffefa, 0.33, 0, { emissive: 0xfff7db });
  const badge = canvas(768, 96);
  badge.fillStyle = "#f8bb38";
  badge.font = "bold 76px Arial";
  badge.fillText("YouthX", 0, 75);
  badge.fillStyle = "#dee5ef";
  badge.font = "38px Arial";
  badge.fillText(" /  GEMSTONE   O1", 285, 68);
  const print = make(0xffffff, 0.68, 0, {
    map: texture(badge),
    transparent: true,
  });
  const coneMat = new T.LineBasicMaterial({
    color: 0x70d5ee,
    transparent: true,
    opacity: 0.68,
  });
  const white = make(0xafc9db, 0.78);
  let p,
    s,
    span,
    cloth,
    cone,
    rollers = [],
    lights = [],
    shape = "",
    surfaceKey = "",
    inkKey = "",
    mode = "iso",
    wire = false,
    technical = false,
    showCone = false;
  let dirty = true;
  function add(name, geometry, material, x, y, z, parent = root) {
    const obj = new T.Mesh(geometry, material);
    obj.name = name;
    obj.position.set(x, y, z);
    obj.castShadow = obj.receiveShadow = true;
    obj.userData.real = material;
    parent.add(obj);
    return obj;
  }
  const box = (n, m, x, y, z, w, h, d, r = 0.7, parent) =>
    add(
      n,
      r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d),
      m,
      x,
      y,
      z,
      parent,
    );
  const cylinder = (n, m, x, y, z, r, h, parent) =>
    add(n, new T.CylinderGeometry(r, r, h, 48), m, x, y, z, parent);
  function cable(points, r, m = black) {
    add(
      "Bağlantı kablosu",
      new T.TubeGeometry(
        new T.CatmullRomCurve3(points.map((a) => new T.Vector3(...a))),
        52,
        r,
        10,
      ),
      m,
      0,
      0,
      0,
    );
  }
  function screw(x, y, z) {
    cylinder("Alyan vida", metal, x, y, z, 3, 2);
    cylinder("Vida yuvası", black, x, y + 1, z, 1.45, 0.25);
  }
  function style() {
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.material = technical ? white : obj.userData.real;
      obj.material.wireframe = wire;
    });
    dirty = true;
  }
  function build() {
    root.traverse((o) => o.geometry?.dispose());
    root.clear();
    rollers = [];
    lights = [];
    const {
      length: L,
      base: B,
      width: W,
      roller: R,
      diameter: D,
      height: H,
    } = p;
    span = L * 0.72;
    const y = 54 + D / 2,
      h = y + (s.r1 + s.r2) / 2 + H,
      post = B / 2 - 27;
    box("Mat taban", black, 0, 13, 0, L, 15, B, 4);
    box("Taban alt profili", metal, 0, 6, 0, L - 8, 2, B - 8);
    const logo = add(
      "YouthX",
      new T.PlaneGeometry(118, 14),
      print,
      -L / 2 + 86,
      21,
      B / 2 - 18,
    );
    logo.rotation.x = -pi / 2;
    logo.castShadow = false;
    for (const k of [-1, 1]) {
      const x = (k * span) / 2;
      const axle = new T.Group();
      root.add(axle);
      axle.position.set(x, y, 0);
      axle.rotation.x = pi / 2;
      const rod = (m, r, l, z = 0) =>
        cylinder("Makara", m, 0, z, 0, r, l, axle);
      rod(pvc, D / 2, R);
      const wrap = rod(spool, 1, W);
      rollers.push({ axle, wrap });
      for (const j of [-1, 1]) {
        const z = j * (R / 2 + 14);
        cylinder(
          "Kauçuk ayak",
          black,
          k * (L / 2 - 28),
          3,
          j * (B / 2 - 26),
          12,
          6,
        );
        box("Makara yatağı", pine, x, (y + 40) / 2, z, 44, y, 19, 2);
        const bearing = cylinder("Rulman", metal, x, y, z + j * 10, 13, 4);
        bearing.rotation.x = pi / 2;
        rod(black, 10, 3, -j * (R / 2 + 28));
        rod(metal, 6, R / 2 + 35, -j * (R / 4 + 17));
        rod(black, 3, 2, -j * (R / 2 + 35));
        box(
          "Konum işareti",
          gold,
          0,
          -j * (R / 2 + 0.5),
          D * 0.39,
          3,
          1,
          7,
          0.2,
          axle,
        );
        screw(x, y + 21, z);
        screw(k * (L / 2 - 14), 21, j * (B / 2 - 14));
      }
      box(
        "Köprü dikmesi",
        pine,
        0,
        (h + 96) / 2,
        k * post,
        h + 56,
        28,
        24,
        1.5,
      ).rotation.z = pi / 2;
      box("Köprü pabucu", metal, 0, 23, k * post, 68, 5, 33);
      for (const j of [-1, 1]) screw(25 * j, 26, k * post);
      for (const j of [-1, 1])
        box("LED taşıyıcı", metal, k * 39, h + 62, j * (post - 24), 55, 5, 14);
      box("Soğutucu", black, k * 61, h + 53, 0, 16, 15, B - 63, 2);
      box("LED difüzörü", led, k * 61, h + 45, 0, 14, 3, B - 66);
      const light = new T.PointLight(0xfff8ed, 11000, 250);
      light.position.set(k * 61, h + 41, 0);
      root.add(light);
      lights.push(light);
    }
    box("Kamera köprüsü", pine, 0, h + 78, 0, B - 14, 24, 39, 2).rotation.y =
      pi / 2;
    for (const k of [-1, 1])
      for (const j of [-1, 1]) screw(j * 10, h + 91, k * post);
    box("Kamera flanşı", black, 0, h + 64, 0, 36, 5, 38);
    cylinder("Kamera tutucu", metal, 0, h + 46, 0, 10, 36);
    cylinder("Sıkma halkası", black, 0, h + 47, 0, 12, 7);
    box("Kamera aparatı", black, 0, h + 28, 0, 46, 5, 46);
    box("IMX477", pcb, 0, h + 22, 0, 38, 2, 38);
    for (const k of [-1, 1])
      for (const j of [-1, 1])
        cylinder("Mesafe parçası", gold, 15 * j, h + 22, 15 * k, 2, 9);
    cylinder("Objektif", black, 0, h + 11, 0, 13, 20);
    for (let i = 0; i < 5; i++)
      cylinder(
        "Netleme halkası",
        i === 3 ? metal : black,
        0,
        h + 3 + i * 3,
        0,
        14,
        1.5,
      );
    cylinder("Lens", glass, 0, h, 0, 11, 2);
    const bx = span * 0.24,
      bz = B / 2 - 29;
    box("Gemstone O1", pcb, bx, 31, bz, 82, 2, 43);
    for (const i of [-1, 1])
      for (const j of [-1, 1])
        cylinder("Kart bağlantısı", gold, bx + i * 36, 27, bz + j * 17, 2, 14);
    for (let i = -5; i <= 5; i++)
      box("Soğutucu kanat", black, bx + i * 2.5, 36, bz, 1.6, 8, 22, 0.2);
    for (let i = -1; i <= 1; i++)
      box("Giriş portu", metal, bx + 32, 37, bz + i * 12, 16, 10, 10);
    for (let i = 0; i < 17; i++)
      cylinder("GPIO", gold, bx - 26 + i * 2.54, 35, bz + 17, 0.6, 7);
    cable(
      [
        [17, h + 22, 0],
        [29, h + 57, 0],
        [25, h + 98, 22],
        [20, h + 101, post - 5],
        [22, h + 75, post],
        [24, 70, post],
        [40, 36, bz],
        [bx - 38, 34, bz],
      ],
      2.8,
    );
    const g = new T.PlaneGeometry(span, W, 150, 54);
    cloth = add("Ham süprem", g, fabric, 0, 0, 0);
    add("Kusur", g, stain, 0, 0, 0).castShadow = false;
    const w = (H * p.sensor) / p.lens / 2,
      d = (w * 9) / 16,
      lines = [];
    for (const k of [-1, 1])
      for (const j of [-1, 1]) {
        const a = [k * d, h - H, j * w];
        lines.push(
          0,
          h,
          0,
          ...a,
          ...a,
          -k * d,
          h - H,
          j * w,
          ...a,
          k * d,
          h - H,
          -j * w,
        );
      }
    cone = new T.LineSegments(
      new T.BufferGeometry().setAttribute(
        "position",
        new T.Float32BufferAttribute(lines, 3),
      ),
      coneMat,
    );
    cone.visible = showCone;
    root.add(cone);
    surfaceKey = inkKey = "";
    style();
  }
  const longitudinal = () => 1 + (p.warp ?? 0.09) * (p.tension - 1);
  const transverse = () => 1 - (p.weft ?? 0.035) * (p.tension - 1);
  // DOM annotations follow the cloth mesh and never enter the camera pipeline.
  const markers = document.createElement("div");
  markers.id = "rigPins";
  container.append(markers);
  let annotations = [];
  function projectMarks() {
    if (!cloth || markers.hidden) return;
    const g = cloth.geometry;
    const { widthSegments: nx, heightSegments: ny } = g.parameters;
    const point = new T.Vector3();
    annotations.forEach((d, i) => {
      const node = markers.children[i];
      const u = 0.5 + ((s.x - d.x) * longitudinal()) / span;
      const v = 0.5 + d.y / p.width;
      node.hidden = u < 0 || u > 1 || v < 0 || v > 1;
      if (node.hidden) return;
      const index = Math.round(v * ny) * (nx + 1) + Math.round(u * nx);
      point.set(
        (u - 0.5) * span,
        g.attributes.position.getY(index),
        d.y * transverse() + s.lateral,
      );
      point.project(cam);
      node.hidden = Math.abs(point.z) > 1;
      node.style.left = (point.x + 1) * 50 + "%";
      node.style.top = (1 - point.y) * 50 + "%";
    });
  }
  function paint(defects) {
    annotations = defects;
    if (markers.childElementCount !== defects.length) {
      markers.replaceChildren(
        ...defects.map((_, i) => {
          const pin = document.createElement("span");
          pin.textContent = i + 1;
          return pin;
        }),
      );
    }
    mask.fillStyle = "#fff";
    mask.fillRect(0, 0, 2048, 1024);
    ink.clearRect(0, 0, 2048, 1024);
    for (const d of defects) {
      const ctx = d.kind === "hole" ? mask : ink;
      const u = 0.5 + ((s.x - d.x) * longitudinal()) / span,
        v = 0.5 + d.y / p.width;
      ctx.save();
      ctx.translate(2048 * u, 1024 * v);
      ctx.scale((2048 * longitudinal()) / span, 1024 / p.width);
      ctx.rotate((-(d.angle || 0) * pi) / 180);
      ctx.scale(
        1,
        d.aspect ?? (["thread", "thin"].includes(d.kind) ? 0.08 : 1),
      );
      ctx.beginPath();
      for (let i = 0; i < 128; i++) {
        const a = (2 * pi * i) / 128,
          r =
            (d.size / 2) *
            (1 +
              (d.kind === "spot" ? 0 : 0.09) *
                (Math.sin(5 * a) + 0.4 * Math.sin(13 * a)));
        ctx.lineTo(r * Math.cos(a), r * Math.sin(a));
      }
      ctx.fillStyle =
        {
          hole: "#000",
          paint:
            {
              black: "#171619",
              blue: "#28499a",
              red: "#b02e2b",
              gray: "#85817e",
            }[d.color] || "#171619",
          spot: "#141313",
          object: "#424952",
          thread: "#67392a",
          thin: "#9a8366",
          oil: "#a38a5977",
        }[d.kind] || "#705438";
      ctx.fill();
      ctx.restore();
    }
    holes.needsUpdate = marks.needsUpdate = true;
  }
  function deform() {
    const g = cloth.geometry,
      { position, uv } = g.attributes;
    const slack = Math.max(0, 1 - p.tension);
    const width = p.width * transverse();
    for (let i = 0; i < position.count; i++) {
      const f = uv.getX(i),
        x = (f - 0.5) * span,
        z = (0.5 - uv.getY(i)) * width;
      const y = 54 + p.diameter / 2 + (1 - f) * s.r1 + f * s.r2;
      const crease = Math.sin(
        z * 0.55 + (x - s.x) * 0.19 + Math.sin(0.16 * (x - s.x)),
      );
      const curl = Math.pow((Math.abs(z) * 2) / width, 14) * (1.5 + 4 * slack);
      position.setXYZ(
        i,
        x,
        y + 4 * f * (1 - f) * (curl - (s.sag || 0) + slack * 3 * crease),
        z + s.lateral,
      );
    }
    position.needsUpdate = true;
    g.computeVertexNormals();
    g.computeBoundingSphere();
    knit.repeat.set(span / longitudinal() / 17, p.width / 17);
    knit.offset.x = -s.x / 17;
  }
  function update(params, state, defects = []) {
    p = {
      width: 150,
      height: 130,
      lens: 6,
      sensor: 6.287,
      length: 600,
      base: 300,
      roller: 200,
      diameter: 50,
      tension: 1,
      light: 1,
      ...params,
    };
    s = {
      x: 0,
      lateral: 0,
      a: 0,
      b: 0,
      r1: p.diameter / 2 + 15,
      r2: p.diameter / 2,
      ...state,
    };
    const key = [
      p.length,
      p.base,
      p.width,
      p.height,
      p.diameter,
      p.roller,
      p.lens,
      p.sensor,
    ].join();
    if (key !== shape) {
      shape = key;
      build();
      fit();
    }
    rollers.forEach(({ axle, wrap }, i) => {
      axle.rotation.set(pi / 2, -(i ? s.b : s.a), 0);
      const r = (i ? s.r2 : s.r1) + 0.08;
      wrap.scale.set(r, 1, r);
      wrap.position.y = s.lateral;
      lights[i].intensity =
        8200 * p.light * (i ? (p.ledRight ?? 1) : (p.ledLeft ?? 1));
    });
    led.emissiveIntensity = p.light;
    const k = [
      s.x,
      s.lateral,
      s.r1,
      s.r2,
      s.sag,
      p.tension,
      p.warp,
      p.weft,
    ].join();
    if (surfaceKey !== k) {
      surfaceKey = k;
      deform();
    }
    const k2 = JSON.stringify([
      defects.length ? s.x : 0,
      p.tension,
      p.warp,
      p.weft,
      defects,
    ]);
    if (inkKey !== k2) {
      inkKey = k2;
      paint(defects);
    }
    dirty = true;
  }
  function fit() {
    if (!p) return;
    const a = cam.aspect;
    const dirs = {
      iso: [0.68, 0.52, 1],
      top: [0, 1, 0.0001],
      front: [0, 0, 1],
      side: [1, 0, 0],
    };
    orbit.target.set(0, (p.height + 120) * 0.48, 0);
    cam.up.set(0, 1, 0);
    cam.fov = 34;
    if (mode === "hq") {
      const y = 54 + p.diameter / 2 + (s.r1 + s.r2) / 2;
      orbit.target.set(0, y, 0);
      cam.position.set(0, y + p.height - 3, 0.001);
      cam.up.set(-1, 0, 0);
      cam.fov = (360 / pi) * Math.atan(p.sensor / (2 * p.lens * a));
    } else {
      const dir = new T.Vector3(...dirs[mode]).normalize();
      const right = new T.Vector3().crossVectors(dir, cam.up).normalize();
      const up = new T.Vector3().crossVectors(right, dir);
      let distance = 0;
      for (const x of [-p.length / 2, p.length / 2])
        for (const z of [-p.base / 2, p.base / 2]) {
          for (const y of [0, 100, p.height + 210]) {
            const q = new T.Vector3(y > 100 ? 0 : x, y, z).sub(orbit.target);
            const reach = Math.max(
              Math.abs(q.dot(right)) / a,
              Math.abs(q.dot(up)),
            );
            distance = Math.max(
              distance,
              q.dot(dir) + (reach * 1.09) / Math.tan((cam.fov * pi) / 360),
            );
          }
        }
      cam.position.copy(orbit.target).addScaledVector(dir, distance);
    }
    cam.updateProjectionMatrix();
    orbit.update();
    dirty = true;
  }
  function resize() {
    const w = container.clientWidth,
      h = container.clientHeight;
    if (!w || !h) return;
    cam.aspect = w / h;
    renderer.setSize(w, h, false);
    fit();
  }
  let measuring = false,
    point = null,
    line = null,
    drag = null;
  function view(name) {
    if (name === "pins") markers.hidden = !markers.hidden;
    else if (name === "wire") {
      wire = !wire;
      style();
    } else if (name === "technical") {
      technical = !technical;
      style();
    } else if (name === "measure") {
      measuring = !measuring;
      point = null;
      if (line) {
        scene.remove(line);
        line.geometry.dispose();
        line = null;
      }
      label.style.display = measuring ? "block" : "none";
      label.textContent = "Ölçüm • İki nokta seçin";
    } else if (name === "cone") {
      showCone = !showCone;
      if (cone) cone.visible = showCone;
    } else if (["iso", "top", "front", "side", "hq"].includes(name)) {
      mode = name;
      fit();
    }
    dirty = true;
  }
  const ray = new T.Raycaster();
  function pick(e) {
    const rect = c.getBoundingClientRect();
    ray.setFromCamera(
      {
        x: (2 * (e.clientX - rect.left)) / rect.width - 1,
        y: 1 - (2 * (e.clientY - rect.top)) / rect.height,
      },
      cam,
    );
    return ray
      .intersectObjects(root.children, true)
      .find((h) => h.object.isMesh && h.object.userData.real !== stain);
  }
  c.addEventListener("dblclick", (e) => {
    const h = pick(e);
    if (measuring) return notify("Kusur eklemek için Ölç modunu kapatın.");
    if (h?.object !== cloth)
      return notify(
        "Krem kumaşa çift tıklayın veya sağdaki kamerayı kullanın.",
      );
    onAdd(
      s.x - h.point.x / longitudinal(),
      (h.point.z - s.lateral) / transverse(),
    );
  });
  c.addEventListener(
    "pointerdown",
    (e) => {
      if (e.button !== 0) return;
      const h = pick(e);
      if (!h) {
        label.style.display = "none";
        return;
      }
      label.style.display = "block";
      label.textContent = h.object.name;
      if (measuring) {
        if (!point) {
          point = h.point;
          label.textContent = "İkinci noktayı seçin";
        } else {
          if (line) {
            scene.remove(line);
            line.geometry.dispose();
          }
          line = new T.Line(
            new T.BufferGeometry().setFromPoints([point, h.point]),
            coneMat,
          );
          scene.add(line);
          dirty = true;
          label.textContent = point.distanceTo(h.point).toFixed(2) + " mm";
          point = null;
        }
      } else if (h.object === cloth) {
        drag = h.point;
        c.setPointerCapture(e.pointerId);
      } else return;
      e.stopImmediatePropagation();
    },
    true,
  );
  c.addEventListener("pointermove", (e) => {
    if (!drag) return;
    pick(e);
    const pt = ray.ray.intersectPlane(
      new T.Plane(new T.Vector3(0, 1, 0), -drag.y),
      new T.Vector3(),
    );
    if (pt && pt.distanceTo(drag) > 0.25) {
      onDrag(pt.x - drag.x, pt.z - drag.z);
      drag = pt;
    }
  });
  c.addEventListener("lostpointercapture", () => (drag = null));
  orbit.addEventListener("change", () => (dirty = true));
  new ResizeObserver(resize).observe(container);
  resize();
  renderer.setAnimationLoop(() => {
    if (dirty && p && container.clientWidth) {
      renderer.render(scene, cam);
      projectMarks();
      dirty = false;
    }
  });
  return { update, view, resize };
}
