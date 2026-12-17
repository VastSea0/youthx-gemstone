import { defectEditor } from "./defects.js";
import { rig } from "./rig.js";
import { scenarios } from "./scenarios.js";
import { extras } from "./extras.js";
import { groups, defaults } from "./controls.js";
const $ = (s) => document.querySelector(s),
  id = (s) => document.getElementById(s);
async function post(path, q = {}) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(q),
  });
  const data = await r.json();
  if (data.error) throw Error(data.error);
  return data;
}
const meta = await post("/meta"),
  p = { ...defaults };
setInterval(() => post("/heartbeat").catch(() => {}), 30000);
if (meta.hardware.Profile === "low") p.res = 320;
let defects = [],
  drag = [0, 0],
  reset = true,
  paused = false,
  replay = false,
  record = null,
  step = 0,
  resume = false,
  last,
  tab,
  scene,
  dynamic,
  history = [],
  fps = 0;
const log = (s) => (id("log").textContent = s);
const fmt = (n, d = 1) => (Number.isFinite(n) ? n.toFixed(d) : "—");
const button = (parent, label, fn) => {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = fn;
  parent.append(el);
  return el;
};
function panel(name, open = false) {
  const d = document.createElement("details");
  d.open = open;
  d.innerHTML = "<summary>" + name + "</summary><div></div>";
  id("settings").append(d);
  return d.lastChild;
}
const marks = panel("Kusur ekle", true);
marks.innerHTML =
  '<label>Tür<select id="kind"><option value="hole">Delik</option><option value="paint">Boya</option><option value="spot">Siyah nokta</option><option value="thread">İplik</option><option value="oil">Yağ</option><option value="object">Nesne</option><option value="thin">İncelme</option></select></label><label>Çap · mm<input type="number" id="size" min=".1" max="60" value="4" step=".05"></label><details><summary>Biçim ve renk</summary><label>Renk<select id="color"><option value="black">Siyah</option><option value="gray">Gri</option><option value="blue">Mavi</option><option value="red">Kırmızı</option></select></label><label>Yoğunluk<input id="density" type=range min=0 max=1 value=1 step=.01></label><label>Yön °<input id="orientation" type=number value=0></label><label>Kenar<input id="edge" type=range min=0 max=.4 step=.01 value=.1></label></details>';
let signature;
const editor = defectEditor(marks, id("cam"), {
  post,
  items: () => defects,
  frame: () => (reset ? null : last),
  replaying: () => replay,
  refresh: () => {
    signature = undefined;
  },
  center: (dx, dy) => {
    paused = true;
    drag = [dx, dy];
    signature = undefined;
    sync();
  },
});
const settings = {};
for (const [i, [name, rows]] of Object.entries(Object.entries(groups))) {
  const el = panel(name);
  if (i === "0") {
    button(el, "IMX477", () => {
      Object.assign(p, { sensor: 6.287, lens: 6, jpeg: 100, res: 1920 });
      sync();
    });
    button(el, "Webcam", () => {
      Object.assign(p, { sensor: 4.8, lens: 3.6, jpeg: 74, res: 1280 });
      sync();
    });
    button(el, "Eni sığdır", () => {
      const angle = Math.abs((p.angle * Math.PI) / 180);
      const span =
        Math.abs(Math.cos(angle)) - (9 / 16) * Math.abs(Math.sin(angle));
      const height = Math.ceil(
        ((p.width + 2 * Math.abs(p.camX - (last?.state?.lateral ?? 0)) + 6) *
          p.lens) /
          (p.sensor * span),
      );
      if (span <= 0 || height > 350) {
        id("log").textContent =
          "En sığmıyor. Kamera dönüşünü, X uzaklığını veya lens odağını azaltın.";
        return;
      }
      p.height = p.focus = Math.max(60, height);
      sync();
    });
    for (const h of [115, 130, 150, 175, 200])
      button(el, h, () => {
        p.height = h;
        sync();
      });
  }
  if (i === "4")
    el.innerHTML =
      '<label>Karar<select id="algorithm"><option>Tam yüzey</option><option>Original</option><option>Shadow</option><option>Guard</option><option>Experimental</option></select></label><label>Deney<select id="method"><option value="hat">Black Hat</option><option value="dog">DoG</option><option value="local">Yerel</option></select></label>';
  if (i === "6")
    el.innerHTML =
      '<label>Sürüş<select id="mode"><option value="manual">Manuel</option><option value="human">İnsan</option><option value="motor">Motor</option></select></label>';
  for (const [k, label, v, min, max, inc = 1] of rows) {
    const l = document.createElement("label");
    l.textContent = label;
    const a = (settings[k] = document.createElement("input"));
    a.id = "p_" + k;
    if (min === undefined) a.type = "checkbox";
    else Object.assign(a, { type: "number", min, max, step: inc });
    a.onchange = () => {
      p[k] =
        a.type === "checkbox"
          ? +a.checked
          : Math.max(min, Math.min(max, +a.value));
      p.roiW = Math.min(p.roiW, 320 - p.roiX);
      p.roiH = Math.min(p.roiH, 180 - p.roiY);
      sync();
    };
    l.append(a);
    el.append(l);
  }
}
for (const k of ["algorithm", "method", "mode"])
  id(k).onchange = (e) => (p[k] = e.target.value);
function sync() {
  for (const [k, a] of Object.entries(settings))
    if (a.type === "checkbox") a.checked = p[k];
    else a.value = p[k];
  for (const k of ["algorithm", "method", "mode", "speed"]) id(k).value = p[k];
  id("unit").textContent = p.speed + " cm/s";
  id("profile").value = p.res;
  id("clock").selectedIndex = +p.gemstone;
  if (paused) id("status").textContent = "Duraklatıldı";
  id("play").textContent = paused ? "▶ Çalıştır" : "Ⅱ Duraklat";
  for (const [k, d] of [
    ["pull", 1],
    ["back", -1],
  ]) {
    id(k).classList.toggle("active", p.direction === d);
    id(k).textContent =
      p.direction === d ? "■ Bırak" : d === 1 ? "▶ Çek" : "◀ Geri";
  }
}
const drive = (d) => {
  p.direction = d;
  resume = true;
  paused = false;
  sync();
};
id("pull").onclick = () => drive(p.direction === 1 ? 0 : 1);
id("back").onclick = () => drive(p.direction === -1 ? 0 : -1);
id("speed").oninput = (e) => {
  p.speed = +e.target.value;
  sync();
};
id("clock").onchange = (e) => (p.gemstone = e.target.selectedIndex);
id("profile").onchange = (e) => (p.res = +e.target.value);
id("play").onclick = () => {
  paused = !paused;
  sync();
};
function restore(params = {}, items = []) {
  Object.keys(p).forEach((k) => delete p[k]);
  Object.assign(p, defaults, params);
  defects = items.map((d) => ({
    x: 0,
    y: 0,
    size: 4,
    kind: "hole",
    id: crypto.randomUUID(),
    ...d,
  }));
  dynamic = null;
  reset = true;
  paused = replay = false;
  drag = [0, 0];
  history = [];
  editor.reset();
  sync();
  select("Simülasyon");
}
id("reset").onclick = () => {
  id("preset").selectedIndex = 0;
  restore();
};
id("rec").onclick = () => {
  record = record ? null : "S" + Date.now();
  id("rec").textContent = record ? "■ Kaydı bitir" : "● Kaydet";
  id("rec").classList.toggle("active", !!record);
  if (record) signature = undefined;
  log(record || "Kayıt durdu · Kayıtlar sekmesinden açabilirsiniz");
};
id("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify({ p, defects, meta }, null, 2)]),
  );
  a.download = "YouthX.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
id("load").onclick = () => id("file").click();
id("file").onchange = async (e) => {
  try {
    const d = JSON.parse(await e.target.files[0].text());
    if (
      !d.p ||
      !Array.isArray(d.defects) ||
      Object.keys(d.p).some((k) =>
        ["__proto__", "constructor", "prototype"].includes(k),
      )
    )
      throw Error("Profil geçersiz");
    restore(d.p, d.defects);
  } catch (e) {
    log(e.message);
  }
};
scenarios.forEach(([title]) => id("preset").add(new Option(title)));
id("preset").onchange = (e) => {
  const s = scenarios[e.target.selectedIndex - 1];
  if (!s) return restore();
  restore(s[1], s[2]);
  dynamic = s[3];
  log(s[0]);
};
try {
  scene = rig(
    id("rig"),
    editor.add3D,
    (dx, dy) => {
      drag[0] += dx;
      drag[1] += dy;
    },
    editor.note,
  );
} catch (e) {
  id("rig").textContent = "WebGL2 açılamadı · " + e.message;
}
for (const [k, l] of Object.entries({
  iso: "İzo",
  top: "Üst",
  front: "Ön",
  side: "Yan",
  hq: "HQ",
  cone: "Görüş",
  wire: "Tel",
  technical: "Teknik",
  measure: "Ölç",
  pins: "İşaretler",
}))
  button(id("views"), l, (e) => {
    scene?.view(k);
    if (["cone", "wire", "technical", "measure", "pins"].includes(k))
      e.target.classList.toggle("active");
  }).classList.toggle("active", k === "pins");
button(id("views"), "⛶", () =>
  document.fullscreenElement
    ? document.exitFullscreen()
    : $("article").requestFullscreen(),
);
const tabs = [
  "Simülasyon",
  "Kamera",
  "Operatör",
  "Kusur laboratuvarı",
  "Algoritmalar",
  "Otomatik testler",
  "Failure Hunter",
  "Performans",
  "Kalibrasyon",
  "Raporlar",
  "Kayıtlar",
];
const buttons = tabs.map((name) => button($("nav"), name, () => select(name)));
function select(name) {
  tab = name;
  replay = false;
  signature = undefined;
  buttons.forEach((b) => b.classList.toggle("active", b.textContent === name));
  const el = id("extra"),
    home = name === tabs[0];
  el.replaceChildren();
  el.hidden = home;
  id("rig").hidden = id("views").hidden = !home;
  if (
    [
      "Otomatik testler",
      "Failure Hunter",
      "Kalibrasyon",
      "Raporlar",
      "Kayıtlar",
    ].includes(name)
  )
    extras(name, el, {
      p,
      post,
      restore,
      showFrame,
      meta,
      pause: () => (replay = true),
      live: () => {
        replay = false;
        signature = undefined;
      },
      frame: () => last,
    });
  else if (!home) {
    el.innerHTML = "<h2>" + name + '</h2><div id="display"></div>';
    if (name === "Kusur laboratuvarı") {
      marks.parentElement.open = true;
      editor.mount(el);
      if (last && !reset) editor.display(last);
    }
    if (name === "Algoritmalar") id("algorithm").closest("details").open = true;
    if (name === "Kamera") settings.height.closest("details").open = true;
  }
}
let shift = false;
window.onkeydown = (e) => {
  if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target.tagName)) return;
  if (e.code === "Space") e.preventDefault();
  if (e.repeat && !["KeyA", "KeyD"].includes(e.code)) return;
  const action = {
    Space: () => id("pull").click(),
    KeyP: () => id("play").click(),
    KeyR: () => id("reset").click(),
    KeyW: () => drive(1),
    KeyS: () => drive(-1),
    KeyA: () => (drag[1] -= 2),
    KeyD: () => (drag[1] += 2),
    KeyF: () => {
      paused = true;
      step += 1 / 120;
      sync();
    },
  };
  shift = e.shiftKey;
  action[e.code]?.();
};
window.onkeyup = (e) => {
  shift = e.shiftKey;
  if (["KeyW", "KeyS"].includes(e.code)) drive(0);
};
const row = (k, v) => '<div class="row">' + k + "<b>" + v + "</b></div>";
function showFrame(d) {
  last = d;
  editor.display(d);
  const s = d.state,
    r = d.result,
    m = r?.model,
    q = d.p,
    w = (q.sensor * q.height) / q.lens,
    mm = w / q.res;
  id("status").style.color = d.image ? "#75dcad" : "#ff9284";
  id("status").textContent = replay
    ? "Kayıt"
    : paused
      ? "Duraklatıldı"
      : d.status;
  id("res").textContent = q.res + " × " + Math.round((q.res * 9) / 16);
  id("algo").textContent = [
    "Tam yüzey",
    "Original",
    "Shadow",
    "Guard",
    "Experimental",
  ].includes(q.algorithm)
    ? q.algorithm
    : "—";
  for (const [k, src] of [
    ["cam", d.image],
    ["analyzed", r?.preview],
  ])
    if (src) id(k).src = src;
    else id(k).removeAttribute("src");
  id("decision").textContent =
    (r?.stop && (r.surface || !m?.reason?.startsWith("DURDUR"))
      ? "DURDUR · "
      : "") +
    (r?.surface
      ? r.surface.label +
        (r.surface.panel ? " · " + r.surface.panel : "") +
        (r.surface.clipped ? " · En kadraja sığmayabilir" : "")
      : m
        ? q.algorithm === "Experimental"
          ? r.count + " koyu bölge"
          : m.reason
        : d.image
          ? "Analiz bekleniyor"
          : d.status);
  id("decision").classList.toggle("warn", !!r?.stop || !!r?.surface?.clipped);
  id("scores").innerHTML =
    (r?.surface ? "<small>Color v2 · sabit ROI karşılaştırması</small>" : "") +
    (m?.scores || [])
      .map(
        (v, i) =>
          '<div class="row">' +
          ["Delik", "Koyu boya", "Renkli boya", "Yabancı nesne"][i] +
          '<span><em style="width:' +
          100 * v +
          '%"></em></span><b>' +
          fmt(v, 3) +
          "</b></div>",
      )
      .join("");
  id("info").innerHTML =
    (r?.surface
      ? row(
          "Kumaş · kare payı",
          "%" +
            fmt(100 * r.surface.fraction, 1) +
            " · " +
            fmt(r.surface.ms, 1) +
            " ms",
        )
      : "") +
    row(
      "Siyah nokta adayı",
      r?.surface?.spots.length ?? m?.spots.length ?? "—",
    ) +
    row("ONNX · sabit ROI", fmt(m?.onnxMs, 2) + " ms") +
    row("Görüş · mm", fmt(w) + " × " + fmt((w * 9) / 16)) +
    row("Ölçek", fmt(mm, 4) + " mm/px") +
    row("Sanal sıcaklık", fmt(s.temp) + " °C");
  id("stats").textContent =
    fmt(s.t, 2) +
    " s    /    " +
    fmt(s.x, 2) +
    " mm    /    " +
    fmt(s.v) +
    " mm/s    /    " +
    fmt(fps) +
    " FPS    /    " +
    d.defects.length +
    " kusur    /    " +
    (s.overhang ? "MAKARA DIŞI" : "Ham krem süprem");
  if (!replay && tab === tabs[0]) scene?.update(q, s, d.defects);
  history.push([s.v, m?.scores?.[0] || 0, m?.scores?.[1] || 0]);
  if (history.length > 360) history.shift();
  const c = id("plot");
  c.width = c.clientWidth;
  const ctx = c.getContext("2d");
  for (const [i, color] of ["#7ec4ee", "#ffbd4b", "#f47879"].entries()) {
    ctx.strokeStyle = color;
    ctx.beginPath();
    history.forEach((a, j) =>
      ctx.lineTo(
        c.width - 4 * (history.length - j),
        i ? 38 - a[i] * 35 : 21 - 16 * Math.tanh(a[i] / 30),
      ),
    );
    ctx.stroke();
  }
  const el = id("display");
  if (!el) return;
  const image = (src, width = 100) =>
    src ? '<img style="width:' + width + '%" src="' + src + '">' : "";
  if (tab === "Kamera") {
    if (!id("largeCamera")) {
      el.innerHTML =
        '<img id="largeCamera" draggable="false" alt="Sanal kamera"><div id="opticalStats"></div>';
      id("largeCamera").onclick = id("cam").onclick;
    }
    if (d.image) id("largeCamera").src = d.image;
    else id("largeCamera").removeAttribute("src");
    id("opticalStats").innerHTML =
      row(
        "0,5 / 1 / 2 mm · px",
        [0.5, 1, 2].map((v) => fmt(v / mm)).join(" / "),
      ) +
      row(
        "Nominal en kapsamı",
        fmt(Math.min(100, (w / q.width) * 100)) + " %",
      ) +
      row(
        "Hareket bulanıklığı",
        fmt((Math.abs(s.v) * q.exposure) / 1000 / mm, 2) + " px",
      ) +
      row("Netlik · Laplace varyansı", fmt(r?.focus));
  }
  if (tab === "Operatör")
    el.innerHTML =
      image(d.image, 49) +
      image(r?.preview, 49) +
      "<h2>" +
      id("decision").textContent +
      "</h2>" +
      id("scores").innerHTML;
  if (tab === "Algoritmalar")
    el.innerHTML =
      image(r?.preview, 65) +
      (r?.surface
        ? row("Tam yüzey", r.surface.label) +
          (r.surface.panel ? row("Panel", r.surface.panel) : "") +
          r.surface.items
            .slice(0, 12)
            .map((item) =>
              row(
                fmt(item.mm, 2) + " mm · " + item.box.slice(0, 2).join(", "),
                item.reason +
                  (item.gain != null ? " · Δ " + fmt(item.gain, 1) : ""),
              ),
            )
            .join("")
        : "") +
      row("Original", m?.original || "—") +
      row("Shadow · öneri", m?.guard || "—") +
      row("Guard", m?.guard || "—") +
      row("Experimental · aday", r?.count ?? "—") +
      row(
        "Üretim · tekil tespit / ROI / toplam (delik ve boya)",
        d.tracking
          ? [
              d.tracking.detected,
              d.tracking.observed,
              d.tracking.physical,
            ].join(" / ")
          : "—",
      ) +
      row(
        "Seçili kutular · sınıfsız TP / FP / FN",
        r ? [r.metrics.tp, r.metrics.fp, r.metrics.fn].join(" / ") : "—",
      );
  if (tab === "Performans")
    el.textContent = JSON.stringify(
      {
        FPS: fps,
        ONNX_ms: m?.onnxMs,
        tam_yuzey_ms: r?.surface?.ms,
        deneysel_ms: r?.ms,
        WebGL2: !!scene,
        WebGPU: !!navigator.gpu,
        donanım: meta.hardware,
        durum: s,
      },
      null,
      2,
    );
  el.style.whiteSpace = ["Performans", "Kusur laboratuvarı"].includes(tab)
    ? "pre-wrap"
    : "normal";
}
sync();
select(location.hash ? "Kayıtlar" : tabs[0]);
id("model").textContent = meta.sha256 ? "Color v2  /  INT8 · CPU" : "Model yok";
log(
  "Kumaşı sürükleyin veya çift tıklayarak kusur ekleyin.    Mavi · hız      Sarı · delik      Kırmızı · koyu boya",
);
let before = performance.now();
async function tick() {
  const now = performance.now(),
    dt = (now - before) / 1000;
  before = now;
  try {
    if (
      !replay &&
      (!paused ||
        reset ||
        step ||
        drag.some(Boolean) ||
        JSON.stringify([p, defects]) !== signature)
    ) {
      signature = JSON.stringify([p, defects]);
      const q = {
        p: {
          ...p,
          speed: shift ? Math.min(30, p.speed * 4) : p.speed,
          ...dynamic?.(reset ? 0 : last?.state.t || 0),
        },
        defects,
        drag,
        dt: reset ? 0 : paused ? step : dt * parseFloat(id("rate").value),
        reset,
        record,
        resume,
      };
      step = 0;
      reset = resume = false;
      drag = [0, 0];
      const d = await post("/tick", q);
      fps = 0.85 * fps + 0.15 / Math.max(0.01, dt);
      if (!replay && !reset) showFrame(d);
    }
  } catch (e) {
    log(e.message);
    console.error(e);
  }
  setTimeout(
    tick,
    replay ? 100 : Math.max(5, 1000 / p.fps - performance.now() + now),
  );
}
tick();
