import {mkdir,readFile,writeFile,copyFile} from "node:fs/promises";
const html = await readFile("web/index.html","utf8");
const assets = {
  "/": ["text/html; charset=utf-8", html],
  "/ekip": ["text/html; charset=utf-8",html],
  "/app.js": ["text/javascript; charset=utf-8",await readFile("web/app.js","utf8")],
  "/style.css": ["text/css; charset=utf-8",await readFile("web/style.css","utf8")],
};
await mkdir("dist/server",{recursive:true});
await mkdir("dist/.openai",{recursive:true});
const source = await readFile("worker/index.js","utf8");
await writeFile("dist/server/index.js",source.replace("/* ASSETS */ null",()=>JSON.stringify(assets)));
await copyFile(".openai/hosting.json","dist/.openai/hosting.json");
