// Grava a tela de espera (espera.html?rec) quadro a quadro pelo Chrome e salva PNGs em quadros/.
// uso: node gravar.mjs [segundos=24] [fps=30]
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { setTimeout as dorme } from 'node:timers/promises';

const DUR = Number(process.argv[2] || 24), FPS = Number(process.argv[3] || 30), N = Math.round(DUR * FPS);
const AQUI = 'D:/Kit Cortes/live/', OUT = AQUI + 'quadros/', PERFIL = AQUI + 'perfil_chrome';
rmSync(OUT, { recursive: true, force: true }); mkdirSync(OUT, { recursive: true });
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--disable-gpu', '--hide-scrollbars',
  '--remote-debugging-port=9333', '--user-data-dir=' + PERFIL, '--window-size=1920,1080', 'about:blank'], { stdio: 'ignore' });
let alvo;
for (let i = 0; i < 40 && !alvo; i++) { await dorme(500); try { const l = await (await fetch('http://127.0.0.1:9333/json')).json(); alvo = l.find(x => x.type === 'page'); } catch {} }
if (!alvo) { console.log('ERRO: Chrome nao abriu'); chrome.kill(); process.exit(1); }
const ws = new WebSocket(alvo.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const esp = new Map();
ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && esp.has(m.id)) { esp.get(m.id)(m); esp.delete(m.id); } };
const cmd = (method, params = {}) => new Promise(r => { const i = ++id; esp.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await cmd('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await cmd('Page.enable');
await cmd('Page.navigate', { url: 'file:///D:/Kit%20Cortes/live/espera.html?rec' });
await dorme(2500);
for (let f = 0; f < N; f++) {
  const r = await cmd('Runtime.evaluate', { expression: `setT(${(f / FPS).toFixed(5)})`, returnByValue: true });
  if (f === 0) console.log('animacoes controladas:', r.result && r.result.result && r.result.result.value);
  await cmd('Runtime.evaluate', { expression: 'new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))', awaitPromise: true });
  const s = await cmd('Page.captureScreenshot', { format: 'png' });
  writeFileSync(OUT + 'q' + String(f).padStart(5, '0') + '.png', Buffer.from(s.result.data, 'base64'));
  if (f % 60 === 0) console.log('quadro', f, 'de', N);
}
ws.close(); chrome.kill(); console.log('ok', N, 'quadros');
