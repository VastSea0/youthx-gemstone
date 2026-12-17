import {spawn,spawnSync} from "node:child_process";
import {createServer} from "node:http";
import {networkInterfaces} from "node:os";
import {Readable} from "node:stream";
import {randomBytes} from "node:crypto";
import {mkdir, link, readFile, readdir, unlink, writeFile} from "node:fs/promises";
import {fileURLToPath} from "node:url";
import {join} from "node:path";
import app from "../dist/server/index.js";

const root = process.env.YOUTHX_DATA_DIR || fileURLToPath(new URL("../local-data/", import.meta.url));
await mkdir(root,{recursive:true,mode:0o700});
const port = Number(process.env.YOUTHX_PORT || 18812);
const lan = process.argv.includes("--lan");
const privateAddress = address => /^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)/.test(address);
const interfaces = Object.values(networkInterfaces()).flat().filter(item =>
  item?.family === "IPv4" && !item.internal && privateAddress(item.address));
const wifi = interfaces.find(item => item.address === process.env.YOUTHX_LAN_IP) ?? interfaces[0];
if (lan && !wifi) throw new Error("Mac'i ortak Wi-Fi'a bağlayın ve tekrar açın.");
const ipNumber = address => address.split(".").reduce((sum, part) => ((sum << 8) | Number(part)) >>> 0,0);
function allowed(address) {
  const ip = address?.replace(/^::ffff:/,"");
  if (ip === "127.0.0.1") return true;
  return lan && privateAddress(ip ?? "") && (ipNumber(ip) & ipNumber(wifi.netmask)) === (ipNumber(wifi.address) & ipNumber(wifi.netmask));
}
const suffix = key => key.match(/^samples\/([0-9a-f-]{36})\.jpg$/)?.[1];
async function readObject(id) {
  try { return JSON.parse(await readFile(join(root,id+".json"),"utf8")); }
  catch (e) { if (e.code === "ENOENT") return null; throw e; }
}

const env = {
  ADMIN_KEY: process.env.YOUTHX_ADMIN_KEY || randomBytes(18).toString("base64url"),
  BUCKET: {
    async put(key, bytes, options) {
      const id = suffix(key);
      if (!id) throw new Error("Geçersiz kayıt kimliği");
      const temp = join(root,`.${id}.${randomBytes(5).toString("hex")}.tmp`);
      const stored = JSON.stringify({key,customMetadata:options.customMetadata,image:Buffer.from(bytes).toString("base64")});
      await writeFile(temp,stored,{mode:0o600,flag:"wx"});
      try { await link(temp,join(root,id+".json")); }
      catch(e) { if (e.code === "EEXIST") return null; throw e; }
      finally { await unlink(temp); }
      return {key};
    },
    async get(key) {
      const id = suffix(key);
      const object = id ? await readObject(id) : null;
      if (!object) return null;
      const bytes = new Uint8Array(Buffer.from(object.image,"base64"));
      return {...object, body:bytes,arrayBuffer:async()=>bytes.buffer};
    },
    async list({cursor,limit,include}) {
      const names = (await readdir(root)).filter(file=>/^[0-9a-f-]{36}\.json$/.test(file)).sort();
      const remaining = cursor ? names.filter(file=>file > cursor) : names;
      const batch = remaining.slice(0,limit);
      const objects = (await Promise.all(batch.map(async file => {
        const id = file.slice(0,-5), key = "samples/"+id+".jpg";
        if (!include?.includes("customMetadata")) return {key};
        const raw = await readObject(id);
        return raw && {key,customMetadata:raw.customMetadata};
      }))).filter(Boolean);
      return {objects,truncated:remaining.length>batch.length,cursor:batch.at(-1)};
    },
  },
};

const studentUrl = `http://${lan ? wifi.address : "127.0.0.1"}:${port}/`;
const defaultQr = fileURLToPath(new URL("../local-data/youthx-qr",import.meta.url));
const qrBinary = process.env.YOUTHX_QR_BINARY || defaultQr;
let qrImage;
function sendQr(url, outgoing) {
  if (url === "/qr.png") {
    if (!qrImage) {
      const result = spawnSync(qrBinary,[],{input:studentUrl,timeout:5000});
      if (result.status === 0) qrImage = result.stdout;
    }
    if (!qrImage) return outgoing.writeHead(503).end();
    return outgoing.writeHead(200,{"Content-Type":"image/png","Cache-Control":"no-store"}).end(qrImage);
  }
  const body = `<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>YouthX · Sınıf QR kodu</title><link rel="stylesheet" href="/style.css">
    <main><h1>Kumaş toplama QR kodu</h1><p class="intro">Mac ve telefonlar aynı Wi-Fi ağındayken telefon kamerasıyla okutun.</p>
    <section class="card"><img src="/qr.png" width="300" height="300" alt="YouthX sınıf bağlantısının QR kodu">
    <p><a href="${studentUrl}">${studentUrl}</a></p></section>
    <p><a href="/ekip">Mac'te ekip arşivini aç</a></p></main></html>`;
  return outgoing.writeHead(200,{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store",
    "Content-Security-Policy":"default-src 'self'; object-src 'none'; base-uri 'none'"}).end(body);
}

createServer(async (incoming,outgoing) => {
  try {
    const peer = incoming.socket.remoteAddress?.replace(/^::ffff:/,"");
    const host = incoming.headers.host;
    if (!allowed(peer) || ![`127.0.0.1:${port}`,`localhost:${port}`,`${wifi?.address}:${port}`].includes(host)) {
      outgoing.writeHead(403).end();
      return;
    }
    const url = new URL(incoming.url,"http://"+host);
    if (peer !== "127.0.0.1" && (["/ekip","/qr","/qr.png"].includes(url.pathname) ||
       (url.pathname.startsWith("/api/") && !["/api/submissions","/api/access"].includes(url.pathname)))) {
      outgoing.writeHead(403).end();
      return;
    }
    if (incoming.method === "GET" && ["/qr","/qr.png"].includes(url.pathname)) {
      sendQr(url.pathname,outgoing);
      return;
    }
    const options = {method:incoming.method,headers:incoming.headers};
    if (incoming.method === "POST") Object.assign(options,{duplex:"half",body:Readable.toWeb(incoming)});
    const response = await app.fetch(new Request(url,options),env,{classroomNetwork:true});
    outgoing.writeHead(response.status,Object.fromEntries(response.headers));
    if (response.body) Readable.fromWeb(response.body).pipe(outgoing);
    else outgoing.end();
  } catch {
    if (!outgoing.headersSent) outgoing.writeHead(500);
    outgoing.end();
  }
}).listen(port,lan ? "0.0.0.0" : "127.0.0.1",()=>{
  console.log(`Öğrenci formu: ${studentUrl}`);
  console.log(`Sınıf QR ekranı: http://127.0.0.1:${port}/qr`);
  console.log(`Sadece Mac'te ekip arşivi: http://127.0.0.1:${port}/ekip`);
  console.log(`Ekip anahtarı: ${env.ADMIN_KEY}`);
  console.log("Fotoğraflar bu Mac'teki local-data klasörüne kaydedilir.");
  if (process.argv.includes("--open-qr")) spawn("open",[`http://127.0.0.1:${port}/qr`],{stdio:"ignore"});
});
