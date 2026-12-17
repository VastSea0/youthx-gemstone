const names = {
  hole: "Delik",
  paint: "Boya",
  clean: "Sağlam",
  spot: "Nokta",
  object: "Nesne",
  oil: "Yağ",
  thread: "İplik",
  thin: "İncelme",
};
const num = (v) => (Number.isFinite(v) ? +v.toFixed(3) : "—");
function options(node, items) {
  node.replaceChildren();
  for (const [k, v] of items) node.add(new Option(v, k));
}
function save(name, data) {
  const a = document.createElement("a");
  a.download = name + ".json";
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function links(el, id, pdf = true) {
  if (!/^[a-zA-Z0-9_-]+$/.test(id)) return;
  const line = document.createElement("p");
  line.textContent = id + "   ";
  for (const ext of ["html", "csv", "json", "pdf"]) {
    if (!pdf && ext === "pdf") continue;
    const a = document.createElement("a");
    a.textContent = ext.toUpperCase();
    a.target = "_blank";
    a.href = "/reports/" + id + "/report." + ext;
    line.append(a, "  ");
  }
  el.append(line);
}

export async function extras(tab, el, api) {
  const root = document.createElement("div");
  root.className = "xlab";
  el.replaceChildren(root);
  root.innerHTML = `<style>
  .xlab .flex{display:flex;flex-flow:row wrap;gap:8px;align-items:center;margin:9px 0}
  .xlab input[type=number]{width:84px}.xlab select,.xlab input{max-width:100%}
  .xlab p{color:#a8b6c4;margin:8px 0}.xlab strong{color:#f4c66a}.xlab .err{color:#ff8e7d}
  .xlab video,.xlab canvas{max-width:100%;max-height:275px;display:block;margin:auto}
  .xlab .field{display:grid;grid-template-columns:1fr 90px 120px;align-items:center;margin:5px 0}
  .xlab .hist{height:58px;display:flex;align-items:end;gap:1px;border-bottom:1px solid #718496}
  .xlab .hist span{flex:1;background:#70c6d1}
  </style><h2></h2><div class="err"></div><div class="body"></div>`;
  const $ = (s) => root.querySelector(s);
  $("h2").textContent = tab;
  const body = $(".body");
  const handle = (fn) => async (e) => {
    try {
      $(".err").textContent = "";
      await fn(e);
    } catch (err) {
      $(".err").textContent = err.message;
    }
  };
  const call = async (path, q = {}) => {
    const r = await api.post(path, q);
    if (r.error) throw Error(r.error);
    return r;
  };
  await handle(async () => {
    if (tab === "Raporlar") {
      const ids = await call("/reports");
      body.textContent = ids.length
        ? "Sentetik deney arşivi"
        : "Önce Otomatik testler sekmesinde bir deney çalıştırın.";
      ids
        .sort()
        .reverse()
        .forEach((id) => links(body, id));
    } else if (tab === "Kalibrasyon" || tab === "Kayıtlar") {
      if (tab === "Kalibrasyon") calibrate(body, $, handle, api);
      else await replay(body, $, handle, api, call, root);
      media(body, $, handle, api, call, root);
    } else experiments(body, $, handle, api, call, tab === "Failure Hunter");
  })();
}

function experiments(body, $, handle, api, call, hunter) {
  body.innerHTML = `<p>Color v2 INT8 · Tek karelik sentetik sahnelerde Original ve Guard kararları ile deneysel adayları karşılaştırın. Sahne aktarımı hareketi sıfırlar. İlk görüntü hız ve bulanıklık açısından farklı olabilir.</p>
    <div class="flex"><select class="target"><option value="mixed">Karışık koşullar</option>
    <option value="hole-vs-paint">Delik ve boya</option><option value="spot">Siyah nokta · 960 px</option><option value="spot-hd">Siyah nokta · 1920 px</option>
    <option value="dust">Lens tozu</option><option value="shadow">Gölge</option><option value="optimize">Eşik optimizasyonu</option></select>
    <label>Adet <input type="number" class="n" required min="1" max="10000" value="50"></label>
    <label>Tohum <input type="number" class="seed" required min="0" max="2147483647" value="42"></label>
    <button class="go primary">${hunter ? "Hata ara" : "Testi çalıştır"}</button></div>
    <p class="status"></p><div class="out" hidden><div class="links"></div><div class="summary"></div>
    <div class="flex"><select class="filter"><option value="errors">Üretim ve ROI sorunları</option>
    <option value="fn">Black hat · Kaçan kusurlar</option><option value="fp">Black hat · Yanlış adaylar</option><option value="all">Tümü</option></select>
    <select class="cases"></select><button class="load">Sahneye aktar</button></div>
    <p class="detail"></p><img hidden class="shot" alt="Yeşil gerçek kutu, kırmızı aday"></div>`;
  const go = $(".go"),
    status = $(".status"),
    list = $(".cases"),
    filter = $(".filter"),
    shot = $(".shot");
  let data, images;
  const estimate = document.createElement("small");
  status.before(estimate);
  const update = () =>
    (estimate.textContent =
      "Yaklaşık " +
      Math.ceil(
        +$(".n").value * ($(".target").value === "hole-vs-paint" ? 0.28 : 0.13),
      ) +
      " sn + rapor süresi · Donanıma göre değişir");
  $(".n").oninput = update;
  $(".target").onchange = update;
  update();
  const current = () => data.rows[+list.value - 1];
  list.onchange = () => {
    const r = current();
    shot.hidden = true;
    $(".load").disabled = !r;
    if (!r) {
      $(".detail").textContent = "Bu filtreye uyan örnek yok.";
      return;
    }
    $(".detail").textContent =
      "Original " +
      r.production.original +
      " · Guard " +
      r.production.guard +
      " · Black hat " +
      r.fn +
      " kaçan, " +
      r.fp +
      " yanlış · Tohum " +
      r.seed +
      " · " +
      r.height +
      " mm · Işık ×" +
      r.light +
      " · " +
      r.v +
      " mm/s";
    if (images.includes(r.id)) {
      shot.src = "/reports/" + data.id + "/" + r.id + ".png";
      shot.hidden = false;
      $(".detail").textContent += " · Yeşil gerçek kutu, kırmızı aday.";
    }
  };
  filter.onchange = () => {
    const rows = data.rows.filter(
      (r) =>
        filter.value === "all" ||
        (filter.value === "errors" ? r.failure : r[filter.value]),
    );
    options(
      list,
      rows.map((r) => [
        r.id,
        "#" +
          r.id +
          " " +
          names[r.kind] +
          " " +
          r.size +
          " mm · " +
          (r.failure || "Sorun işaretlenmedi"),
      ]),
    );
    list.onchange();
  };
  $(".load").onclick = handle(() =>
    api.restore({ ...current().p, method: "hat" }, current().defects),
  );
  go.onclick = handle(async () => {
    if (!$(".n").reportValidity() || !$(".seed").reportValidity()) return;
    go.disabled = true;
    $(".out").hidden = true;
    status.textContent = "Kareler işleniyor ve rapor oluşturuluyor…";
    try {
      data = await call("/bench", {
        target: $(".target").value,
        n: +$(".n").value,
        seed: +$(".seed").value,
      });
    } catch (e) {
      status.textContent = "Deney tamamlanamadı.";
      throw e;
    } finally {
      go.disabled = false;
    }
    const prod = data.production;
    status.textContent =
      data.n +
      " kare · " +
      num(data.seconds) +
      " s · Üretim p50 / p95 · " +
      prod.p50_p95_ms.map(num).join(" / ") +
      " ms" +
      (prod.spots
        ? " · Siyah nokta duyarlılığı " + num(prod.spots.recall)
        : "");
    $(".out").hidden = false;
    $(".links").replaceChildren();
    links($(".links"), data.id, !data.pdfError);
    const summary = $(".summary");
    summary.replaceChildren();
    function line(text, tag = "div") {
      const n = document.createElement(tag);
      n.textContent = text;
      summary.append(n);
      return n;
    }
    for (const [name, q] of Object.entries(data.surface || {})) {
      line(name + " · " + q.n + " karede doğru eşleşme", "h3");
      line(
        "Original " +
          q.original +
          " · Guard " +
          q.guard +
          " · Tam yüzey " +
          q.surface +
          " · Ek kutu " +
          q.extraBoxes,
      );
      if (q.bySize)
        line(
          Object.entries(q.bySize)
            .sort(([a], [b]) => Number(a) - Number(b))
            .map(([size, v]) => size + " mm " + v.join(" → "))
            .join("  /  "),
        );
    }
    for (const key of ["original", "guard"]) {
      const rows = Object.entries(prod[key]).filter(
        ([, q]) => Object.keys(q).length,
      );
      if (rows.length)
        line(
          (key === "original" ? "Original" : "Guard") +
            " • Gerçek sınıf → karar",
          "strong",
        );
      for (const [k, q] of rows)
        line(
          names[k] +
            " → " +
            Object.entries(q)
              .map(([v, n]) => v + " × " + n)
              .join(" · "),
        );
    }
    line("Deneysel adaylar", "strong");
    for (const [m, q] of Object.entries(data.comparison)) {
      const n = line(
        m +
          " · Duyarlılık " +
          num(q.recall) +
          " · Kesinlik " +
          num(q.precision) +
          " · " +
          q.fp +
          " yanlış",
      );
      if (q.recall != null) {
        const bar = document.createElement("meter");
        bar.value = q.recall;
        n.prepend(bar, " ");
      }
    }
    const cfg = data.suggested;
    if (cfg)
      line(
        "Ayrı kalibrasyon örneklerinden öneri · " +
          cfg.method +
          " · Eşik " +
          cfg.contrastLimit +
          " · En az " +
          cfg.area +
          " px². Otomatik uygulanmadı.",
        "p",
      );
    images = data.rows
      .filter(
        (r) => r.failure || (data.target === "optimize" && (r.fp || r.fn)),
      )
      .slice(0, 6)
      .map((r) => r.id);
    filter.value = hunter ? "errors" : "all";
    filter.onchange();
  });
}
async function replay(body, $, handle, api, call, root) {
  body.innerHTML = `<div class="flex"><select class="session"></select><button class="open">Aç</button><button class="live">Canlıya dön</button></div>
    <div class="flex"><button class="play">Oynat</button><input class="seek" type="range" style="flex:1" min="0" max="0" value="0"><span class="idx index"></span></div>
    <button class="again">Mevcut eşiklerle yeniden analiz et</button><p class="info">Üst araç çubuğundan kayıt oluşturabilirsiniz.</p>`;
  const list = $(".session"),
    seek = $(".seek"),
    play = $(".play");
  let playing = false,
    seq = 0;
  function stop() {
    playing = false;
    play.textContent = "Oynat";
  }
  async function frame(i, recalc = false) {
    if (!list.value) throw Error("Kayıt bulunamadı.");
    api.pause();
    const token = ++seq;
    const d = await call("/replay", {
      id: list.value,
      index: i,
      p: recalc ? api.p : null,
    });
    if (!root.isConnected || seq !== token) return;
    seek.max = d.total - 1;
    seek.value = i;
    $(".idx").textContent =
      i + 1 + " / " + d.total + " · " + num(d.capture) + " s";
    const r = d.result;
    $(".info").textContent =
      (recalc ? "Yeni analiz" : "Kayıt") +
      " · " +
      (r
        ? (r.surface ? "Tam yüzey · " + r.surface.label + " / " : "") +
          "Original " +
          r.model?.original +
          " · Guard " +
          r.model?.guard +
          " · " +
          r.metrics.fn +
          " kaçan · " +
          r.metrics.fp +
          " yanlış alarm"
        : "Analiz yok");
    api.showFrame(d);
  }
  $(".open").onclick = list.onchange = handle(() => {
    stop();
    return frame(0);
  });
  seek.oninput = handle(() => {
    stop();
    return frame(+seek.value);
  });
  $(".again").onclick = handle(() => {
    stop();
    return frame(+seek.value, true);
  });
  $(".live").onclick = () => {
    stop();
    seq++;
    api.live();
  };
  play.onclick = handle(async () => {
    if (playing) return stop();
    playing = true;
    play.textContent = "Duraklat";
    let i = +seek.value >= +seek.max ? 0 : +seek.value;
    try {
      while (playing && root.isConnected && i <= +seek.max) {
        await frame(i++);
        await new Promise((r) => setTimeout(r, 80));
      }
    } finally {
      stop();
    }
  });
  const meta = await call("/meta");
  options(
    list,
    meta.sessions
      .sort()
      .reverse()
      .map((id) => [id, id]),
  );
  const requested = location.hash.slice(1);
  if (requested && meta.sessions.includes(requested)) list.value = requested;
  if (list.value && root.isConnected) await frame(0);
}

function calibrate(body, $, handle, api) {
  body.innerHTML = `<p>1 · Ölçüleri girin ve kaynağını belirtin. UNKNOWN değerleri mevcut ayarı korur.</p><div class="fields"></div>
    <div class="flex"><button class="apply">Ölçüleri uygula</button><button class="export">Profili indir</button></div>
    <p>2 · Cetvel, sağlam kumaş ve kusurlu kareleri sırayla yükleyin. Parlaklık ve Laplasyen varyansını aynı çözünürlük ve kadrajda karşılaştırın.</p>`;
  const fields = [
    ["height", "Yükseklik · mm", 20, 500],
    ["width", "Kumaş · mm", 100, 300],
    ["lens", "Lens · mm", 0.5, 100],
    ["sensor", "Sensör eni · mm", 0.5, 40],
    ["distortion", "Distorsiyon", -0.5, 0.5],
    ["roi", "ROI · %", 5, 100],
    ["light", "LED katsayısı", 0, 4],
    ["inference", "Çıkarım · ms", 1, 30000],
    ["initialTemp", "Başlangıç · °C", 0, 120],
    ["fps", "Kamera FPS", 1, 120],
  ];
  const getters = [];
  for (const [key, title, min, max] of fields) {
    const row = document.createElement("div");
    row.className = "field";
    row.innerHTML =
      '<span></span><input type="number" step="any"><select></select>';
    const [name, input, status] = row.children;
    name.textContent = title;
    Object.assign(input, { min, max, value: api.p[key] ?? "" });
    options(
      status,
      ["ESTIMATED", "MEASURED", "SIMULATED", "UNKNOWN"].map((v) => [v, v]),
    );
    if (api.p[key] == null) status.value = "UNKNOWN";
    $(".fields").append(row);
    getters.push(() => {
      if (
        status.value !== "UNKNOWN" &&
        (!input.value || !input.checkValidity())
      )
        throw Error(title + " • " + min + " – " + max);
      return [
        key,
        {
          value: status.value === "UNKNOWN" ? null : Number(input.value),
          source: status.value,
        },
      ];
    });
  }
  $(".apply").onclick = handle(() => {
    const params = { ...api.p };
    for (const read of getters) {
      const [k, r] = read();
      if (r.value != null) params[k] = r.value;
    }
    api.restore(params, api.frame()?.defects || []);
  });
  $(".export").onclick = handle(() =>
    save("kalibrasyon", Object.fromEntries(getters.map((fn) => fn()))),
  );
}

function media(body, $, handle, api, call, root) {
  const box = document.createElement("div");
  body.append(box);
  box.innerHTML = `<hr><strong>Yerel görüntü veya video</strong>
    <p>PNG, JPEG, BMP veya tarayıcının çözebildiği bir video seçin. Videoyu istediğiniz karede duraklatın. Analiz yalnızca bu bilgisayarda yapılır.</p>
    <input type="file" accept="image/png,image/jpeg,image/bmp,.mp4,.avi,.mov">
    <button class="webcam">Yerel kamerayı aç</button><video controls muted hidden></video>
    <div class="flex"><button class="inspect">Kareyi analiz et</button><select class="kind"></select>
    <button class="save">Etiketi kaydet</button></div><canvas hidden></canvas>
    <p class="mediaStatus"></p><div class="compare"></div>`;
  const file = $("input[type=file]"),
    video = $("video"),
    canvas = $("canvas"),
    msg = $(".mediaStatus");
  const ctx = canvas.getContext("2d"),
    kind = $(".kind");
  options(kind, [
    ["unknown", "Etiketsiz"],
    ["ruler", "Cetvel"],
    ...Object.entries(names),
  ]);
  let url, source, result, stamp, filename, first;
  const stopCamera = () => {
    video.srcObject?.getTracks().forEach((t) => t.stop());
    video.srcObject = null;
    $(".webcam").textContent = "Yerel kamerayı aç";
  };
  $(".webcam").onclick = handle(async () => {
    if (video.srcObject) {
      stopCamera();
      source = null;
      video.hidden = true;
      return;
    }
    const stream = await navigator.mediaDevices.getUserMedia({
      video: true,
      audio: false,
    });
    if (!root.isConnected) {
      stream.getTracks().forEach((t) => t.stop());
      return;
    }
    source = video;
    filename = "webcam";
    result = null;
    video.srcObject = stream;
    video.hidden = false;
    $(".webcam").textContent = "Kamerayı kapat";
    await video.play();
  });
  file.onchange = handle(async () => {
    const f = file.files[0];
    if (!f) return;
    stopCamera();
    filename = f.name;
    result = source = first = null;
    if (url) URL.revokeObjectURL(url);
    video.pause();
    video.hidden = canvas.hidden = true;
    msg.textContent = "";
    $(".compare").replaceChildren();
    url = URL.createObjectURL(f);
    if (/\.(mp4|avi|mov)$/i.test(filename)) {
      video.hidden = false;
      video.onerror = () =>
        (msg.textContent = "Video çözülemedi. H.264 MP4 biçimini deneyin.");
      video.src = url;
      source = video;
    } else {
      const img = new Image();
      img.src = url;
      await img.decode();
      source = img;
      $(".inspect").click();
    }
  });
  function describe(r, title) {
    const bar = document.createElement("div");
    bar.className = "hist";
    const max = Math.max(...r.hist, 0.001);
    r.hist.forEach((v, i) => {
      const s = document.createElement("span");
      s.style.height = (v / max) * 100 + "%";
      s.title = i * 8 + "–" + (i * 8 + 7) + " • %" + num(v * 100);
      bar.append(s);
    });
    const detail = document.createElement("p");
    detail.textContent =
      title +
      " · Parlaklık " +
      num(r.mean) +
      " · σ " +
      num(r.std) +
      " · Netlik " +
      num(r.focus) +
      " · RGB " +
      r.bgr.slice().reverse().map(num).join(" / ");
    $(".compare").append(detail, bar);
  }
  $(".inspect").onclick = handle(async () => {
    if (!source) throw Error("Önce görüntü seçin.");
    video.pause();
    stamp = source === video ? video.currentTime : null;
    const w = source.videoWidth || source.naturalWidth,
      h = source.videoHeight || source.naturalHeight;
    if (!w) throw Error("Kare henüz hazır değil.");
    const scale = Math.min(1, 1920 / Math.max(w, h));
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    canvas.hidden = false;
    first = null;
    ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
    result = await call("/media", {
      image: canvas.toDataURL("image/png"),
      p: api.p,
    });
    ctx.strokeStyle = "#ffbf36";
    ctx.lineWidth = 2;
    if (result.surface) {
      const overlay = new Image();
      overlay.src = result.preview;
      await overlay.decode();
      ctx.drawImage(overlay, 0, 0);
    } else for (const b of result.boxes) ctx.strokeRect(...b);
    msg.textContent =
      canvas.width +
      " × " +
      canvas.height +
      " px · " +
      (result.surface
        ? result.surface.label + " · Ölçek kamera ayarından tahmini"
        : result.count + " deneysel aday") +
      " · " +
      num(result.surface?.ms ?? result.ms) +
      " ms · İki noktaya tıklayarak piksel mesafesini ölçün.";
    msg.textContent +=
      " Original · " +
      result.model.original +
      " / Guard · " +
      result.model.guard;
    $(".compare").replaceChildren();
    describe(result, "Yüklenen kare");
    const frame = api.frame();
    if (frame?.image)
      describe(
        await call("/media", { image: frame.image, p: api.p }),
        "Son önizleme",
      );
  });
  canvas.onclick = (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = ((e.clientX - rect.left) * canvas.width) / rect.width,
      y = ((e.clientY - rect.top) * canvas.height) / rect.height;
    if (first) {
      ctx.strokeStyle = "#40deca";
      ctx.beginPath();
      ctx.moveTo(...first);
      ctx.lineTo(x, y);
      ctx.stroke();
      msg.textContent =
        "Uzunluk • " + num(Math.hypot(x - first[0], y - first[1])) + " px";
      first = null;
    } else {
      first = [x, y];
      msg.textContent = "İkinci noktayı seçin.";
    }
  };
  $(".save").onclick = handle(() => {
    if (!result) throw Error("Önce kareyi analiz edin.");
    save("etiket", {
      filename,
      seconds: stamp,
      kind: kind.value,
      width: canvas.width,
      height: canvas.height,
      analysis: result,
    });
  });
  const observer = new MutationObserver(() => {
    if (!root.isConnected) {
      stopCamera();
      video.pause();
      if (url) URL.revokeObjectURL(url);
      observer.disconnect();
    }
  });
  observer.observe(document.body, { childList: true, subtree: true });
}
