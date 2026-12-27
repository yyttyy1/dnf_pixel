import { mkdirSync, readFileSync, existsSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { dirname, join } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { once } from 'node:events';
import assert from 'node:assert/strict';

export async function until(description, poll, timeout = 6000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const value = await poll();
    if (value) return value;
    await delay(35);
  }
  throw new Error(`Timed out: ${description}`);
}

export async function runBrowser(out, report, test) {
  const executable = [process.env['ProgramFiles(x86)'] + '/Microsoft/Edge/Application/msedge.exe',
    process.env.ProgramFiles + '/Google/Chrome/Application/chrome.exe'].find(existsSync);
  assert(executable, 'Edge or Chrome is required');
  const profile = join(out, 'profile');
  mkdirSync(profile);
  const proc = spawn(executable, ['--headless=new', '--disable-gpu', '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--disable-background-networking', '--disable-extensions', '--no-first-run', '--disable-sync', '--no-default-browser-check',
    '--disable-component-update', '--mute-audio', 'about:blank'], { windowsHide: true, stdio: 'ignore' });
  const ended = once(proc, 'exit');
  const pending = new Map();
  let seq = 0, socket, sessionId, loaded = 0;
  const call = (method, params = {}, id = sessionId) => new Promise((resolve, reject) => {
    const request = ++seq;
    const timeout = setTimeout(() => { pending.delete(request); reject(Error(`CDP timeout: ${method} ${params.expression?.slice(0,100) ?? ''}`)); }, 15000);
    pending.set(request, msg => {
      clearTimeout(timeout);
      if (msg.error) reject(new Error(`${method}: ${msg.error.message}`)); else resolve(msg.result);
    });
    socket.send(JSON.stringify({ method, params, id: request, sessionId: id }));
  });
  const errors = report.browserErrors = [];
  const downloads = report.downloads = [];
  const requestUrls = new Map();
  try {
    const [port, path] = await until('DevToolsActivePort', () => {
      // On Windows Edge can transfer control to a new process on first launch.
      if (proc.exitCode) throw Error(`Browser exited: ${proc.exitCode}`);
      const file = join(profile, 'DevToolsActivePort');
      if (!existsSync(file)) return;
      const lines = readFileSync(file, 'utf8').trim().split(/\r?\n/);
      if (lines[1]) return lines;
    }, 15000);
    assert(/^\d+$/.test(port) && path.startsWith('/devtools/browser/'));
    socket = new WebSocket(`ws://127.0.0.1:${port}${path}`);
    await once(socket, 'open');
    socket.onmessage = ({ data }) => {
      const msg = JSON.parse(data);
      if (msg.id) { pending.get(msg.id)?.(msg); pending.delete(msg.id); return; }
      const p = msg.params;
      switch (msg.method) {
        case 'Page.loadEventFired': if (msg.sessionId===sessionId) loaded++; break;
        case 'Runtime.exceptionThrown': errors.push(p.exceptionDetails.exception?.description ?? p.exceptionDetails.text); break;
        case 'Runtime.consoleAPICalled': if (p.type === 'error') errors.push(p.args.map(a => a.value ?? a.description).join(' ')); break;
        case 'Log.entryAdded': if (p.entry.level === 'error') errors.push(`${p.entry.text}: ${p.entry.url ?? ''}`); break;
        case 'Network.requestWillBeSent':
          requestUrls.set(p.requestId, p.request.url);
          if (/^https?:/i.test(p.request.url)) errors.push(`remote asset: ${p.request.url}`);
          break;
        case 'Network.loadingFailed': if (!p.canceled && p.errorText !== 'net::ERR_ABORTED') errors.push(`${p.errorText}: ${requestUrls.get(p.requestId)}`); break;
        case 'Browser.downloadWillBegin': downloads.push({ id: p.guid, name: p.suggestedFilename }); break;
        case 'Browser.downloadProgress': {
          const file = downloads.find(x => x.id === p.guid);
          if (file) file.state = p.state;
          break;
        }
      }
    };
    report.browser = (await call('Browser.getVersion')).product;
    await call('Browser.setDownloadBehavior', { behavior:'allow', downloadPath: out, eventsEnabled: true });
    const { targetId } = await call('Target.createTarget', { url: 'about:blank' });
    ({ sessionId } = await call('Target.attachToTarget', { targetId, flatten: true }));
    for (const section of ['Page','Runtime','Network','Log']) await call(section+'.enable');
    const evaluate = async (fn, ...args) => {
      const expression = `(${fn})(${args.map(x => JSON.stringify(x)).join(',')})`;
      const { result, exceptionDetails } = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (exceptionDetails) throw Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
      return result.value;
    };
    const click = async (selector, ratio = 0.5) => {
      const pos = await evaluate((sel, frac) => {
        const el = [...document.querySelectorAll(sel)].find(e => e.getClientRects().length);
        if (!el || el.disabled) throw Error('missing/hidden/disabled: ' + sel);
        el.scrollIntoView({ block:'center', behavior:'instant' });
        const r = el.getBoundingClientRect();
        const x = r.left + r.width*frac, y = r.top + r.height/2;
        const top = document.elementFromPoint(x, y);
        if (!el.contains(top)) throw Error(`obscured: ${sel} by ${top?.outerHTML.slice(0,120)}`);
        return { x,y };
      }, selector, ratio);
      for (const type of ['mousePressed','mouseReleased']) await call('Input.dispatchMouseEvent', { ...pos, type, button:'left', clickCount:1 });
    };
    const capture = async name => {
      const {data} = await call('Page.captureScreenshot', { format:'png' });
      writeFileSync(join(out, name+'.png'), Buffer.from(data,'base64'));
    };
    const navigate = async url => {
      const old = loaded;
      if (url) await call('Page.navigate', {url}); else await call('Page.reload');
      await until('load event',()=>loaded>old,15000);
    };
    try { await test({ call, evaluate, click, capture, navigate }); }
    catch (error) { await capture('failed').catch(() => {}); throw error; }
  } finally {
    if (socket?.readyState === WebSocket.OPEN) {
      sessionId = undefined;
      await call('Browser.close').catch(() => {});
      socket.close();
    } else if (proc.exitCode == null) proc.kill();
    await Promise.race([ended, delay(4000, null, {ref:false})]);
    if (proc.exitCode !== null && dirname(realpathSync(profile)) === realpathSync(out)) {
      try { rmSync(profile, {recursive:true, maxRetries:8}); }
      catch { report.profileRetained = true; }
    }
  }
}
