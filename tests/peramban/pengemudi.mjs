// Pengemudi Chrome headless (CDP) untuk mencoba frontend terhadap server asli dengan data sementara.
import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const APL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const PORT = Number(process.env.UJI_PORT ?? 8797);
const PORT_CDP = Number(process.env.UJI_PORT_CDP ?? 9337);
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
export const URL0 = `http://127.0.0.1:${PORT}/`;
export const tidur = (ms) => new Promise((r) => setTimeout(r, ms));
/** Sandi uji dibuat acak tiap kali jalan dan tidak ditulis ke mana pun. */
export const SANDI = `uji-${crypto.randomUUID()}`;
export const AKUN = { pemilik: 'pemilik-uji', tim: 'tim-uji' };

function jalankanServer(dir) {
  // HOME palsu supaya impor tidak menyalin berkas video asli dari laptop.
  const env = { ...process.env, HOME: dir, KONTEN_DATA: path.join(dir, 'data'), KONTEN_PORT: String(PORT), PYTHONDONTWRITEBYTECODE: '1' };
  const kelola = (args, input, wajib = true) => {
    const r = spawnSync('python3', [path.join(APL, 'kelola.py'), ...args], { env, input, encoding: 'utf8', cwd: APL });
    if (wajib && r.status !== 0) throw new Error(`kelola ${args[0]} gagal: ${(r.stderr || r.stdout).slice(-600)}`);
  };
  for (const [peran, nama] of Object.entries(AKUN)) kelola(['akun', nama, '--peran', peran], `${SANDI}\n`);
  // Berkas video tidak ada di HOME palsu, jadi impor wajar melaporkan masalah.
  kelola(['impor', 'benih/planner.json'], undefined, false);
  const server = spawn('python3', [path.join(APL, 'server.py')], { env, cwd: APL, stdio: ['ignore', 'ignore', 'pipe'] });
  // Tampilkan hanya galat server; baris permintaan biasa dibuang.
  server.stderr.on('data', (d) => { if (/Traceback|Galat server/.test(String(d))) process.stdout.write(String(d)); });
  return server;
}

async function sambungChrome() {
  let daftar = [];
  for (let i = 0; i < 80 && !daftar.some((t) => t.type === 'page'); i += 1) {
    await tidur(250);
    daftar = await fetch(`http://127.0.0.1:${PORT_CDP}/json/list`).then((r) => r.json()).catch(() => []);
  }
  const ws = new WebSocket(daftar.find((t) => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((r) => { ws.onopen = r; });
  return ws;
}

function protokol(ws) {
  let id = 0;
  const tunggu = new Map();
  const catatan = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id) { tunggu.get(d.id)?.(d); tunggu.delete(d.id); return; }
    if (d.method === 'Runtime.exceptionThrown') catatan.push(`EXC ${d.params.exceptionDetails.exception?.description ?? d.params.exceptionDetails.text}`);
    if (d.method === 'Log.entryAdded' && d.params.entry.source !== 'network') catatan.push(`LOG ${d.params.entry.text}`);
    if (d.method === 'Page.javascriptDialogOpening') catatan.push(`DIALOG NATIF ${d.params.message}`);
  };
  const cdp = (method, params = {}) => new Promise((r) => { id += 1; tunggu.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
  return { cdp, catatan };
}

function alat({ cdp }) {
  const q = (s) => JSON.stringify(s);
  const nilai = async (kode) => {
    const r = await cdp('Runtime.evaluate', { expression: kode, returnByValue: true, awaitPromise: true });
    if (r.result.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description ?? `eval gagal: ${kode}`);
    return r.result.result.value;
  };
  const padaElemen = (s, badan) => nilai(`(()=>{const e=document.querySelector(${q(s)});if(!e)throw new Error('tidak ada '+${q(s)});${badan}})()`);
  return {
    nilai,
    buka: async (hash = '') => { await cdp('Page.navigate', { url: `${URL0}${hash}` }); await tidur(800); },
    segar: async () => { await cdp('Page.reload'); await tidur(900); },
    hash: async (h) => { await nilai(`location.hash=${q(h)}`); await tidur(350); },
    klik: async (s, jeda = 450) => { await padaElemen(s, 'e.click()'); await tidur(jeda); },
    isi: (s, v) => padaElemen(s, `e.focus();e.value=${q(v)};e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))`),
    /** Teks yang terlihat; elemen "hidden" dianggap kosong (innerText-nya tetap berisi teks lama). */
    teks: (s = '#isi') => nilai(`(()=>{const e=document.querySelector(${q(s)});return !e||e.hidden?'':e.innerText})()`),
    ada: (s) => nilai(`Boolean(document.querySelector(${q(s)}))`),
    /** Panggilan API langsung dari halaman (memakai sesi yang sedang masuk), tanpa lewat keadaan aplikasi. */
    api: (metode, jalur, isi) => nilai(`fetch(${q(jalur)},{method:${q(metode)},headers:{'X-Konten':'1','Content-Type':'application/json'}${isi === undefined ? '' : `,body:${q(JSON.stringify(isi))}`}}).then(async r=>({status:r.status,...await r.json()}))`),
    ukuran: async (w, h = 900) => { await cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 }); await tidur(300); },
    foto: async (berkas) => {
      const r = await cdp('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
      writeFileSync(berkas, Buffer.from(r.result.data, 'base64'));
    },
    berkas: async (s, paths) => {
      const root = (await cdp('DOM.getDocument', { depth: 1 })).result.root.nodeId;
      const nodeId = (await cdp('DOM.querySelector', { nodeId: root, selector: s })).result.nodeId;
      if (!nodeId) throw new Error(`tidak ada input ${s}`);
      await cdp('DOM.setFileInputFiles', { nodeId, files: paths });
      await tidur(1000);
    },
  };
}

/** Nyalakan server dan Chrome; "selesai" mematikan keduanya (hanya proses milik sendiri) dan menghapus data sementara. */
export async function mulai() {
  const dir = mkdtempSync(path.join(tmpdir(), 'konten-uji-'));
  const server = jalankanServer(dir);
  const chrome = spawn(CHROME, [
    '--headless=new', `--user-data-dir=${path.join(dir, 'chrome')}`, `--remote-debugging-port=${PORT_CDP}`,
    '--no-first-run', '--disable-gpu', 'about:blank',
  ], { stdio: 'ignore' });
  const ws = await sambungChrome();
  const p = protokol(ws);
  for (const m of ['Runtime.enable', 'Log.enable', 'Page.enable', 'DOM.enable', 'Network.enable']) await p.cdp(m);
  const selesai = async () => {
    ws.close();
    chrome.kill();
    server.kill();
    await tidur(600);
    rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  };
  return { dir, cdp: p.cdp, catatan: p.catatan, tidur, selesai, ...alat(p) };
}

export async function masuk(h, peran = 'pemilik') {
  await h.isi('[data-form="masuk"] [name=nama]', AKUN[peran]);
  await h.isi('[data-form="masuk"] [name=sandi]', SANDI);
  await h.klik('[data-form="masuk"] button:not([type="button"])', 1200);
}

let gagal = 0;
let lulus = 0;
export function cek(nama, benar, info = '') {
  if (benar) { lulus += 1; return; }
  gagal += 1;
  console.log(`GAGAL ${nama}${info ? `: ${String(info).slice(0, 400)}` : ''}`);
}
export function rekap(catatan) {
  cek('tanpa exception/galat konsol', !catatan.length, catatan.join(' | '));
  console.log(`lulus ${lulus}, gagal ${gagal}`);
  process.exitCode = gagal ? 1 : 0;
}
