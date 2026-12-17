const names = {
  hole: "Delik",
  paint: "Boya",
  spot: "Siyah nokta",
  thread: "İplik",
  object: "Nesne",
  thin: "İncelme",
  oil: "Yağ",
};

export function defectEditor(container, camera, api) {
  container.insertAdjacentHTML(
    "beforeend",
    `
    <button id="addMark" class="primary">+ Kusur ekle</button>
    <button id="scatter">Rastgele</button>
    <div class="markActions"><button id="undo">Geri al</button>
    <button id="clear">Temizle</button><small id="markCount"></small></div>
    <div id="markNote" role="status"></div>
    <small>Kameraya tek tıkla, 3B kumaşa çift tıkla.</small>`,
  );
  const el = (id) => document.getElementById(id);
  let busy = false,
    generation = 0,
    latest = null;
  const note = (message) => {
    latest = null;
    el("markNote").textContent = message;
  };

  function controls() {
    const count = api.items().length;
    el("markCount").textContent = count + " kusur";
    el("undo").disabled = el("clear").disabled = !count || api.replaying();
    el("addMark").disabled = el("scatter").disabled = busy;
  }

  function editable() {
    if (api.replaying()) {
      note("Kayıt açık. Önce Canlıya dön düğmesine basın.");
      return false;
    }
    return true;
  }

  async function insert({ position, point, randomize = false } = {}) {
    if (!editable() || busy) return;
    const frame = api.frame();
    if (!frame) return note("İlk kare hazırlanıyor. Birazdan tekrar deneyin.");
    if (!position && (!frame.image || frame.p.freeze)) {
      return note("Canlı kamerayı açın veya 3B kumaşa çift tıklayın.");
    }
    const size = el("size").valueAsNumber,
      kind = el("kind").value;
    if (!(size >= 0.1 && size <= 60)) {
      el("size").focus();
      return note("0,1 ile 60 mm arasında bir çap girin.");
    }
    const density = Number(el("density").value);
    if (!density)
      return note("Görünür bir iz için yoğunluğu sıfırdan büyük seçin.");
    const mark = {
      id: crypto.randomUUID(),
      kind,
      size,
      density,
      color: el("color").value,
      angle: Number(el("orientation").value),
      roughness: kind === "spot" ? 0 : Number(el("edge").value),
    };
    const token = generation;
    busy = true;
    controls();
    try {
      if (!position) {
        const result = await api.post("/place", {
          p: frame.p,
          state: frame.state,
          defects: api.items(),
          size,
          point,
          randomize,
        });
        if (generation !== token || !editable()) return;
        position = result.position;
      }
      if (!position)
        return note(
          point
            ? "Bu nokta kumaşın dışında. Krem yüzeyi seçin."
            : "Boş alan yok. Çapı küçültün veya kamerada bir nokta seçin.",
        );
      api.items().push({ ...mark, ...position });
      note(names[kind] + " eklendi · " + size + " mm");
      latest = mark.id;
      api.refresh();
    } catch (error) {
      note("Eklenemedi · " + error.message);
    } finally {
      busy = false;
      controls();
    }
  }

  function remove(index, count = 1) {
    if (!editable()) return;
    generation++;
    api.items().splice(index, count);
    latest = null;
    note(count > 1 ? "Kusurlar temizlendi." : "Kusur kaldırıldı.");
    controls();
    api.refresh();
  }
  el("addMark").onclick = () => insert();
  el("scatter").onclick = () => insert({ randomize: true });
  el("undo").onclick = () => remove(-1);
  el("clear").onclick = () => remove(0, api.items().length);
  function click(e) {
    // The right-hand preview uses object-fit: contain. Exclude letterboxing.
    const img = e.currentTarget,
      r = img.getBoundingClientRect();
    const ratio = img.naturalWidth / img.naturalHeight;
    if (!Number.isFinite(ratio)) return;
    const w = Math.min(r.width, r.height * ratio),
      h = w / ratio;
    const x = (e.clientX - r.left - (r.width - w) / 2) / w;
    const y = (e.clientY - r.top - (r.height - h) / 2) / h;
    if (x < 0 || x > 1 || y < 0 || y > 1)
      return note("Görüntünün içini seçin.");
    insert({ point: [x, y] });
  }
  camera.onclick = click;
  camera.title = "Kumaşa kusur eklemek için tıklayın";
  camera.draggable = false;
  function mount(parent) {
    parent.innerHTML = `<div class="markHeader"><b>Kusur laboratuvarı</b><small id="visibleCount"></small></div>
      <p>Soldan tür ve çap seçin. İzi yerleştirmek için kumaşa tıklayın.</p>
      <div class="markPreview"><img id="surface" draggable="false" alt="Sanal kamera">
      <div id="pins"></div></div><div id="markList"></div>`;
    el("surface").onclick = click;
  }
  let listKey;
  function display(frame) {
    controls();
    const visible = new Map((frame.truth || []).map((d) => [d.id, d]));
    const added = frame.defects.find((d) => d.id === latest);
    if (added && !api.replaying()) {
      const state = !frame.image
        ? frame.status
        : frame.p.freeze
          ? "Kamera donuk"
          : visible.has(latest)
            ? "Kadrajda"
            : "Kamera dışında veya örtülü";
      el("markNote").textContent = names[added.kind] + " · " + added.size + " mm · " + state;
    }
    const img = el("surface");
    if (!img) return;
    if (frame.image) img.src = frame.image;
    else img.removeAttribute("src");
    el("visibleCount").textContent = frame.image
      ? visible.size + " görünür / " + frame.defects.length + " toplam"
      : frame.status;
    const list = el("markList");
    const key = JSON.stringify(frame.defects);
    if (list.dataset.ready !== "yes" || key !== listKey) {
      listKey = key;
      list.dataset.ready = "yes";
      list.replaceChildren();
      frame.defects.forEach((d, i) => {
        const line = document.createElement("div");
        const label = document.createElement("span");
        label.textContent =
          i + 1 + " · " + (names[d.kind] || "Kusur") + " · " + d.size + " mm";
        const state = document.createElement("small");
        const focus = document.createElement("button");
        focus.textContent = "Kadrajla";
        focus.title = "Duraklat ve kumaşı kamera merkezine taşı";
        focus.onclick = () => {
          const current = api.frame();
          if (!current || !editable()) return;
          const { p, state } = current;
          const sy = 1 + p.warp * (p.tension - 1);
          const sx = 1 - p.weft * (p.tension - 1);
          latest = d.id;
          api.center(
            d.x + p.camY / sy - state.x,
            p.camX - d.y * sx - state.lateral,
          );
        };
        const del = document.createElement("button");
        del.textContent = "Sil";
        del.onclick = () => {
          const index = api.items().findIndex((item) => item.id === d.id);
          if (index >= 0) remove(index);
        };
        line.append(label, state, focus, del);
        list.prepend(line);
      });
    }
    const pins = el("pins");
    pins.replaceChildren();
    frame.defects.forEach((d, i) => {
      const item = visible.get(d.id);
      const status =
        list.children[frame.defects.length - 1 - i].querySelector("small");
      status.textContent = !item ? "Görünmüyor" : "Kadrajda";
      if (!item) return;
      const [x, y, w, h] = item.box;
      const pin = document.createElement("span");
      pin.textContent = i + 1;
      pin.style.left = (100 * (x + w / 2)) / frame.p.res + "%";
      pin.style.top = (100 * (y + h / 2)) / ((frame.p.res * 9) / 16) + "%";
      pins.append(pin);
    });
  }
  controls();
  return {
    mount,
    display,
    note,
    add3D: (x, y) => insert({ position: { x, y } }),
    reset: () => {
      generation++;
      latest = null;
      note("");
      controls();
    },
  };
}
