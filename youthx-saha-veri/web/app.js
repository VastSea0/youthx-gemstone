"use strict";
const $ = id => document.getElementById(id);
const types = {fabric:"Temiz kumaş",background:"Kumaş yok",defect:"Kusurlu kumaş"};
const labels = {oil:"Yağ lekesi",discoloration:"Sprey boya / renk lekesi",hole:"Delik / yırtık",scratch:"Çizik / yüzey kesiği",texture:"Dokuma bozukluğu",foreign_object:"Kumaş üzerindeki yabancı cisim",other:"Diğer kusur"};

function message(element, text, bad = false) {
  element.textContent = text;
  element.dataset.error = String(bad);
}

async function responseJson(response) {
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || "Bağlantı kurulamadı. Tekrar deneyin.");
  return result;
}

function rectangles(container, boxes, pending) {
  container.replaceChildren(...[...boxes,pending].filter(Boolean).map(({box}, index) => {
    const [l,t,r,b] = box;
    const element = document.createElement("div");
    element.className = "rect";
    Object.assign(element.style,{left:l/100+"%",top:t/100+"%",width:(r-l)/100+"%",height:(b-t)/100+"%"});
    const number = document.createElement("b");
    number.textContent = index+1;
    element.append(number);
    return element;
  }));
}

function sampleId() {
  const data = crypto.getRandomValues(new Uint8Array(16));
  data[6] = data[6] & 15 | 64;
  data[8] = data[8] & 63 | 128;
  const hex = Array.from(data,n=>n.toString(16).padStart(2,"0")).join("");
  return [hex.slice(0,8),hex.slice(8,12),hex.slice(12,16),hex.slice(16,20),hex.slice(20)].join("-");
}

async function openCollector() {
  const note = $("join-note");
  note.hidden = false;
  const invitation = new URLSearchParams(location.hash.slice(1)).get("davet");
  const access = /^[a-zA-Z0-9_-]{32,64}$/.test(invitation ?? "") ? {"X-YouthX-Invitation":invitation} : {};
  try {
    const result = await responseJson(await fetch("/api/access",{headers:access,signal:AbortSignal.timeout(6000)}));
    if (!result.ok) throw new Error("Öğrenci bağlantısını yeniden aç.");
    note.hidden = true;
    collector(access);
  } catch (e) {
    message(note,e.name === "TypeError" || e.name === "TimeoutError" ?
      "Bağlantı kurulamadı. Wi-Fi’ı kontrol edip sayfayı yenile." : e.message,true);
  }
}

function collector(access) {
  $("collector").hidden = false;
  const form = $("capture-form"), status = $("capture-status"), stage = $("stage");
  const picker = $("label"), send = $("send"), group = $("group"), confirmed = $("confirmed");
  let photo = null, boxes = [], draw = null, sending = false, converting = false, photoUrl;
  const kind = () => form.querySelector('input[name="kind"]:checked').value;
  for (const [id,label] of Object.entries(labels)) picker.append(new Option(label,id));
  group.value = sessionStorage.getItem("youthx-group") || "";

  function render() {
    $("annotation").hidden = !photo;
    $("tools").hidden = kind() !== "defect";
    stage.classList.toggle("is-drawing",kind() === "defect");
    const marks = kind() === "defect" ? boxes : [];
    rectangles($("overlay"), marks, draw ? {box:draw.box} : null);
    $("boxes").replaceChildren(...marks.map((mark,index) => {
      const item = document.createElement("li"), label = document.createElement("span"), remove = document.createElement("button");
      label.textContent = `${index+1}. ${labels[mark.label]}`;
      remove.type = "button";
      remove.textContent = "Kutuyu sil";
      remove.setAttribute("aria-label",`${index+1}. kutuyu sil`);
      remove.onclick = () => { if (!sending) { boxes.splice(index,1); render(); } };
      item.append(label,remove);
      return item;
    }));
    send.disabled = sending || converting || !photo || !confirmed.checked ||
      (kind() === "defect" && !boxes.length);
    send.textContent = sending ? "Gönderiliyor…" : "Ekibe gönder";
  }

  async function choose(input) {
    const original = input.files[0];
    input.value = "";
    if (!original || sending || converting) return;
    if (original.size > 40 * 1024 * 1024) { message(status,"Daha küçük bir fotoğraf seç.",true); return; }
    converting = true;
    render();
    const sourceUrl = URL.createObjectURL(original);
    try {
      const image = new Image();
      await new Promise((resolve,reject) => {
        image.onload = resolve; image.onerror = reject; image.src = sourceUrl;
      });
      const canvas = document.createElement("canvas");
      const scale = Math.min(1,1152/Math.max(image.naturalWidth,image.naturalHeight));
      canvas.width = Math.round(image.naturalWidth*scale);
      canvas.height = Math.round(image.naturalHeight*scale);
      if (Math.min(canvas.width,canvas.height) < 80) throw new Error("Fotoğraf çok küçük.");
      canvas.getContext("2d",{alpha:false}).drawImage(image,0,0,canvas.width,canvas.height);
      let blob;
      for (const quality of [.84,.67,.48]) {
        blob = await new Promise(resolve => canvas.toBlob(resolve,"image/jpeg",quality));
        if (blob && blob.size <= 390000) break;
      }
      if (!blob || blob.size > 390000) throw new Error("Fotoğraf çok büyük. Daha yakın çek.");
      if (photoUrl) URL.revokeObjectURL(photoUrl);
      photo = {id:sampleId(),blob};
      photoUrl = URL.createObjectURL(blob);
      $("photo").src = photoUrl;
      boxes = [];
      confirmed.checked = false;
      message(status,"");
    } catch (e) {
      message(status,e?.message || "Fotoğraf açılamadı. Telefon kamerasıyla yeniden çek.",true);
    } finally {
      URL.revokeObjectURL(sourceUrl);
      converting = false;
      render();
    }
  }

  for (const id of ["camera","library"]) $(id).onchange = () => choose($(id));
  for (const input of form.querySelectorAll('input[name="kind"],#confirmed')) input.onchange = render;
  const point = event => {
    const r = stage.getBoundingClientRect(), limit = n => Math.max(0,Math.min(10000,Math.round(n*10000)));
    return [limit((event.clientX-r.left)/r.width),limit((event.clientY-r.top)/r.height)];
  };
  const area = ([x,y],[a,b]) => [Math.min(x,a),Math.min(y,b),Math.max(x,a),Math.max(y,b)];
  stage.onpointerdown = event => {
    if (!photo || sending || kind() !== "defect" || draw || boxes.length >= 12 || event.button > 0) return;
    const start = point(event);
    draw = {id:event.pointerId,start,box:area(start,start)};
    stage.setPointerCapture(event.pointerId);
  };
  stage.onpointermove = event => {
    if (draw?.id !== event.pointerId) return;
    draw.box = area(draw.start,point(event));
    rectangles($("overlay"),boxes,{box:draw.box});
  };
  stage.onpointerup = event => {
    if (draw?.id !== event.pointerId) return;
    const box = area(draw.start,point(event));
    if (box[2]-box[0]>=30 && box[3]-box[1]>=30) boxes.push({box,label:picker.value});
    draw = null;
    render();
  };
  stage.onpointercancel = () => { draw = null; render(); };
  form.onsubmit = async event => {
    event.preventDefault();
    if (send.disabled || !form.reportValidity()) return;
    sending = true;
    message(status,"Fotoğraf yükleniyor…");
    render();
    const selected = kind();
    try {
      const data = await new Promise((resolve,reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = reject;
        reader.readAsDataURL(photo.blob);
      });
      const piece = group.value.trim().toUpperCase();
      const response = await fetch("/api/submissions", {method:"POST",headers:{"Content-Type":"application/json",...access},
        body:JSON.stringify({id:photo.id,image:data,group:piece,kind:selected,confirmed:true,boxes:selected==="defect"?boxes:[]}),
        signal:AbortSignal.timeout(20000)});
      await responseJson(response);
      sessionStorage.setItem("youthx-group",piece);
      photo = null;
      boxes = [];
      confirmed.checked = false;
      URL.revokeObjectURL(photoUrl);
      photoUrl = "";
      $("photo").removeAttribute("src");
      message(status,"Gönderildi. Yeni bir fotoğraf ekleyebilirsin.");
    } catch(e) {
      message(status,e?.name === "TypeError" || e?.name === "TimeoutError" ? "Ağ bağlantısı kesildi. Fotoğraf açık; tekrar gönder." : e?.message || "Gönderim başarısız.",true);
    } finally {
      sending = false;
      render();
    }
  };
  render();
}

function team() {
  $("team").hidden = false;
  const status = $("team-status"), list = $("samples"), download = $("export");
  let key = "", previewUrl;
  const request = (path, admin = key) => fetch(path, {headers:admin ? {Authorization:"Bearer "+admin} : {}});
  async function preview(sample) {
    try {
      const response = await request("/api/image/"+sample.id);
      if (!response.ok) await responseJson(response);
      const image = await response.blob();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(image);
      $("review-photo").src = previewUrl;
      $("review-title").textContent = sample.group+" · "+types[sample.kind];
      $("review-labels").textContent = sample.boxes.map((x,i) => `${i+1}. ${labels[x.label]}`).join(" · ");
      rectangles($("review-overlay"),sample.boxes);
      $("team-preview").hidden = false;
      $("team-preview").scrollIntoView({block:"start"});
    } catch (e) { message(status,e.message,true); }
  }
  const hosted = location.protocol === "https:";
  async function loadSamples(candidate = "") {
    download.disabled = true;
    list.replaceChildren();
    $("team-preview").hidden = true;
    message(status,"Numuneler okunuyor…");
    try {
      const samples = [];
      let cursor;
      do {
        const query = cursor ? "?cursor="+encodeURIComponent(cursor) : "";
        const page = await responseJson(await request("/api/samples"+query,candidate));
        samples.push(...page.items);
        cursor = page.cursor;
      } while(cursor);
      key = candidate;
      $("admin-key").value = "";
      $("owner-login").hidden = true;
      download.disabled = samples.length === 0;
      const counts = {};
      for (const sample of samples) counts[sample.kind] = (counts[sample.kind] ?? 0) + 1;
      message(status,samples.length ? Object.entries(counts).map(([kind,n])=>`${types[kind]} ${n}`).join(" · ") : "Henüz numune yok.");
      for (const sample of samples.sort((a,b)=>b.created.localeCompare(a.created))) {
        const item = document.createElement("li"), button = document.createElement("button");
        button.textContent = `${sample.group} · ${types[sample.kind]}${sample.boxes.length ? " · "+sample.boxes.length+" kutu" : ""}`;
        button.onclick = () => preview(sample);
        item.append(button);
        list.append(item);
      }
    } catch(e) {
      if (hosted && !candidate) $("owner-login").hidden = false;
      message(status,e.message,true);
    }
  }
  $("team-form").onsubmit = event => {
    event.preventDefault();
    loadSamples($("admin-key").value.trim());
  };
  if (hosted) {
    $("archive-key-label").hidden = true;
    $("admin-key").disabled = true;
    $("archive-load").textContent = "Yenile";
    loadSamples();
  }
  download.onclick = async () => {
    download.disabled = true;
    try {
      const response = await request("/api/export");
      if (!response.ok) await responseJson(response);
      const url = URL.createObjectURL(await response.blob());
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "youthx-numuneler.jsonl";
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch(e) { message(status,e.message,true); }
    finally { download.disabled = false; }
  };
}

if (location.pathname === "/ekip") team();
else openCollector();
