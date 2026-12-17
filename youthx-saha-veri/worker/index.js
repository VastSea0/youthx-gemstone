const assets = /* ASSETS */ null;
const labels = new Set(["oil", "discoloration", "hole", "scratch", "texture", "foreign_object", "other"]);
const kinds = new Set(["fabric", "background", "defect"]);
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const prefix = "samples/";
const MAX_BODY = 570_000;
const MAX_IMAGE = 400_000;
const headers = {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Robots-Tag":"noindex, nofollow"};
const encoder = new TextEncoder();

const json = (body, status = 200) => Response.json(body, {status, headers});
const failure = (message, status = 400) => json({error:message}, status);
const name = id => prefix + id + ".jpg";
const error = message => new TypeError(message);

async function authorized(value, secret) {
  if (!secret || !value || value.length > 128) return false;
  const hashes = await Promise.all([value, secret].map(text => crypto.subtle.digest("SHA-256",encoder.encode(text))));
  const a = new Uint8Array(hashes[0]), b = new Uint8Array(hashes[1]);
  let different = 0;
  for (let i = 0; i < a.length; i++) different |= a[i] ^ b[i];
  return different === 0;
}

async function archiveAccess(request, env) {
  const provided = request.headers.get("Authorization")?.replace(/^Bearer /,"");
  if (await authorized(provided,env.ADMIN_KEY)) return true;
  // Sites supplies these reserved headers after authenticating the visitor.
  if (!request.headers.get("oai-authenticated-user-id")) return false;
  const email = request.headers.get("oai-authenticated-user-email")?.trim().toLowerCase();
  return authorized(email,env.ARCHIVE_OWNER_EMAIL);
}

async function body(request) {
  if (request.headers.get("content-type")?.split(";")[0] !== "application/json") throw error("Geçersiz gönderim biçimi.");
  if (Number(request.headers.get("content-length")) > MAX_BODY) throw error("Fotoğraf çok büyük.");
  const stream = request.body?.getReader();
  if (!stream) throw error("Gönderim boş.");
  const decoder = new TextDecoder();
  let bytes = 0, result = "";
  for (;;) {
    const {done, value} = await stream.read();
    if (done) break;
    bytes += value.byteLength;
    if (bytes > MAX_BODY) {
      await stream.cancel();
      throw error("Fotoğraf çok büyük.");
    }
    result += decoder.decode(value, {stream:true});
  }
  return JSON.parse(result + decoder.decode());
}

export function cleanJpeg(data) {
  if (typeof data !== "string" || data.length > Math.ceil(MAX_IMAGE / 3) * 4) throw error("Fotoğraf çok büyük.");
  const input = Uint8Array.from(atob(data), c => c.charCodeAt(0));
  const invalid = () => error("JPEG fotoğraf okunamadı. Fotoğrafı yeniden seçin.");
  if (input.length < 100 || input.length > MAX_IMAGE || input[0] !== 255 || input[1] !== 216) throw invalid();
  const parts = [input.subarray(0,2)];
  let offset = 2, scans = 0, width = 0, height = 0;
  while (offset < input.length) {
    const start = offset;
    if (input[offset++] !== 255) throw invalid();
    while (input[offset] === 255) offset++;
    const marker = input[offset++];
    if (marker === 217) {
      if (!scans || !width || !height || offset !== input.length) throw invalid();
      parts.push(input.subarray(start, offset));
      const result = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0));
      let pos = 0;
      for (const part of parts) { result.set(part, pos); pos += part.length; }
      return {image:result,width,height};
    }
    const length = (input[offset] << 8) | input[offset+1];
    const end = offset + length;
    if (length < 2 || end > input.length) throw invalid();
    if ([192,193,194].includes(marker)) {
      if (length < 8) throw invalid();
      height = (input[offset+3] << 8) | input[offset+4];
      width = (input[offset+5] << 8) | input[offset+6];
      if (Math.min(width,height) < 80 || Math.max(width,height) > 1280) throw error("Fotoğraf boyutu geçersiz.");
    }
    if (!(marker >= 224 && marker <= 239) && marker !== 254) parts.push(input.subarray(start,end));
    offset = end;
    if (marker === 218) {
      scans++;
      while (offset < input.length - 1) {
        if (input[offset] === 255) {
          const next = input[offset+1];
          if (next !== 0 && !(next >= 208 && next <= 215)) break;
          offset++;
        }
        offset++;
      }
      parts.push(input.subarray(end,offset));
    }
  }
  throw invalid();
}

function validate(value) {
  if (!value || !uuid.test(value.id) || !/^K[0-9]{2,4}$/.test(value.group) ||
      !kinds.has(value.kind) || value.confirmed !== true || !Array.isArray(value.boxes) || value.boxes.length > 12)
    throw error("Numune kodunu, sınıfı ve kadraj onayını kontrol edin.");
  if ((value.kind === "defect") !== (value.boxes.length > 0))
    throw error("Kusurlu kumaş için en az bir kutu çizin.");
  const boxes = value.boxes.map(item => {
    if (!item || !labels.has(item.label) || !Array.isArray(item.box) || item.box.length !== 4 ||
        item.box.some(n => !Number.isInteger(n) || n < 0 || n > 10000)) throw error("Kusur etiketi veya kutusu geçersiz.");
    const [left,top,right,bottom] = item.box;
    if (right-left < 30 || bottom-top < 30) throw error("Kusur kutusu çok küçük.");
    return {label:item.label,box:item.box};
  });
  return {id:value.id,group:value.group,kind:value.kind,boxes};
}

function metadata(object) {
  if (!object) return null;
  return JSON.parse(object.customMetadata.record);
}

function base64(bytes) {
  const chunks = [];
  for (let i = 0; i < bytes.length; i += 8192) chunks.push(String.fromCharCode(...bytes.subarray(i,i+8192)));
  return btoa(chunks.join(""));
}

async function* exportRows(bucket) {
  let cursor;
  do {
    const page = await bucket.list({prefix,limit:100,cursor});
    for (const entry of page.objects) {
      const object = await bucket.get(entry.key);
      if (object) yield encoder.encode(JSON.stringify({...metadata(object),image:base64(new Uint8Array(await object.arrayBuffer()))}) + "\n");
    }
    cursor = page.truncated ? page.cursor : undefined;
  } while (cursor);
}

function exportData(bucket) {
  const iterator = exportRows(bucket);
  return new Response(new ReadableStream({
    async pull(controller) {
      try {
        const next = await iterator.next();
        if (next.done) controller.close();
        else controller.enqueue(next.value);
      } catch (e) { controller.error(e); }
    },
    async cancel() { await iterator.return(); },
  }),{headers:{...headers,"Content-Type":"application/x-ndjson","Content-Disposition":'attachment; filename="youthx-numuneler.jsonl"'}});
}

export default {
  async fetch(request, env, context) {
    const url = new URL(request.url), path = url.pathname;
    if (request.method === "GET" && assets[path]) {
      const [type, content] = assets[path];
      return new Response(content,{headers:{...headers,"Content-Type":type,
        "Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self';"}});
    }
    if (!path.startsWith("/api/")) return failure("Sayfa bulunamadı.",404);
    if (!env.BUCKET) return failure("Fotoğraf deposu hazırlanıyor.",503);
    try {
      const checkingAccess = path === "/api/access" && request.method === "GET";
      const submitting = path === "/api/submissions" && request.method === "POST";
      if (checkingAccess || submitting) {
        // The local adapter verifies the client address. Hosted uploads require the invitation link.
        if (context?.classroomNetwork !== true &&
            !(await authorized(request.headers.get("X-YouthX-Invitation"),env.INVITATION_TOKEN)))
          return failure("Bu formu açmak için sana verilen öğrenci bağlantısını kullan.",401);
        if (checkingAccess) return json({ok:true});
        const raw = await body(request);
        const record = validate(raw);
        const {image,width,height} = cleanJpeg(raw.image);
        const stored = {...record,width,height,created:new Date().toISOString()};
        await env.BUCKET.put(name(record.id),image,{
          httpMetadata:{contentType:"image/jpeg"},customMetadata:{record:JSON.stringify(stored)},
          onlyIf:{etagDoesNotMatch:"*"},
        });
        return json({ok:true,id:record.id},201);
      }
      if (request.method !== "GET" || !(await archiveAccess(request,env)))
        return failure("Ekip arşivi için site sahibi hesabıyla giriş yap.",401);
      if (path === "/api/samples") {
        const cursor = url.searchParams.get("cursor") || undefined;
        const page = await env.BUCKET.list({prefix,limit:100,cursor,include:["customMetadata"]});
        return json({items:page.objects.map(metadata).filter(Boolean),cursor:page.truncated ? page.cursor : null});
      }
      if (path === "/api/export") return exportData(env.BUCKET);
      const id = path.split("/").at(-1);
      if (path === "/api/image/" + id && uuid.test(id)) {
        const object = await env.BUCKET.get(name(id));
        if (!object) return failure("Numune bulunamadı.",404);
        return new Response(object.body,{headers:{...headers,"Content-Type":"image/jpeg"}});
      }
      return failure("Sayfa bulunamadı.",404);
    } catch (e) {
      if (e instanceof SyntaxError || e instanceof TypeError || e.name === "InvalidCharacterError")
        return failure(e.message);
      return failure("Sunucu gönderimi tamamlayamadı. Tekrar deneyin.",503);
    }
  },
};
