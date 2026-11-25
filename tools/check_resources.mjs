#!/usr/bin/env node
// CEA-008 monthly Resources check (Kimo, Nov 24, 2026). Node built-ins only. Read-only on the site.
// Run by Jim or night shift (agents never use the internet):  node tools/check_resources.mjs [output folder]
// For each link in data/resources.js: does it load, did it move to another site, did its title change since last month.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import https from 'node:https'; import http from 'node:http';
const SITE = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const OUT = process.argv[2] || path.join(process.env.HOME || '.', 'Documents/OffGround/exchange/resources_check');
fs.mkdirSync(OUT, { recursive: true });
const ctx = {}; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(SITE, 'data/resources.js'), 'utf8') + ';this.R=CEA_RESOURCES;', ctx);
const list = ctx.R;
const today = new Date().toLocaleDateString('en-CA'); // local date, YYYY-MM-DD
const prevFile = fs.readdirSync(OUT).filter(f => /^resources_check_\d{4}-\d{2}-\d{2}\.json$/.test(f) && !f.includes(today)).sort().pop();
const prev = prevFile ? Object.fromEntries(JSON.parse(fs.readFileSync(path.join(OUT, prevFile), 'utf8')).map(r => [r.u, r])) : {};
const host = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };
function get(u, hops = 0) {
  return new Promise(res => {
    let lib; try { lib = new URL(u).protocol === 'http:' ? http : https; } catch { return res({ err: 'bad address' }); }
    const req = lib.get(u, { timeout: 25000, headers: { 'User-Agent': 'Mozilla/5.0 (Macintosh; CleanEnergyAtlas link check)', 'Accept': 'text/html,*/*' } }, r => {
      if (r.statusCode >= 300 && r.statusCode < 400 && r.headers.location && hops < 6) { r.resume(); return res(get(new URL(r.headers.location, u).href, hops + 1)); }
      let body = ''; r.setEncoding('utf8');
      r.on('data', c => { if (body.length < 200000) body += c; });
      r.on('end', () => { const m = /<title[^>]*>([\s\S]*?)<\/title>/i.exec(body); res({ status: r.statusCode, final: u, title: m ? m[1].replace(/\s+/g, ' ').trim().slice(0, 120) : '' }); });
    });
    req.on('timeout', () => { req.destroy(); res({ err: 'no answer in 25 s' }); });
    req.on('error', e => res({ err: e.code || e.message }));
  });
}
const rows = [];
for (const r of list) {
  const g = await get(r.u);
  const p = prev[r.u]; const flags = [];
  if (g.err) flags.push('DEAD? ' + g.err);
  else if (g.status === 403 || g.status === 429) flags.push('BLOCKED ' + g.status + ' (site may refuse scripts; open it by hand)');
  else if (g.status >= 400) flags.push('DEAD ' + g.status);
  if (g.final && host(g.final) && host(g.final) !== host(r.u)) flags.push('MOVED to ' + host(g.final));
  if (p && p.title && g.title && p.title !== g.title) flags.push('TITLE CHANGED (was: ' + p.title + ')');
  rows.push({ g: r.g, n: r.n, u: r.u, status: g.status || null, final: g.final || null, title: g.title || '', err: g.err || null, flags, checked: today });
  process.stdout.write((flags.length ? 'FLAG ' : 'OK   ') + r.n + (flags.length ? '  [' + flags.join('; ') + ']' : '') + '\n');
}
fs.writeFileSync(path.join(OUT, 'resources_check_' + today + '.json'), JSON.stringify(rows, null, 1));
const bad = rows.filter(r => r.flags.length);
let md = '# Resources check ' + today + '\n\nChecked ' + rows.length + ' links from data/resources.js. ' + (rows.length - bad.length) + ' OK, ' + bad.length + ' flagged.' + (prevFile ? ' Compared with ' + prevFile + '.' : ' First run: no earlier check to compare titles with.') + '\n\n';
md += '## Flagged (Liz reviews; Jim approves any change)\n' + (bad.length ? bad.map(r => '- ' + r.n + ': ' + r.flags.join('; ') + '\n  ' + r.u).join('\n') : '- None') + '\n\n';
md += '## OK\n' + rows.filter(r => !r.flags.length).map(r => '- ' + r.n + ' (' + r.status + ')').join('\n') + '\n';
fs.writeFileSync(path.join(OUT, 'resources_check_' + today + '.md'), md);
console.log('== ' + (rows.length - bad.length) + ' OK, ' + bad.length + ' flagged. Report: ' + path.join(OUT, 'resources_check_' + today + '.md'));
