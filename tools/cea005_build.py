#!/usr/bin/env python3
"""CEA-005 Step A (Kimo, Nov 24 2026). Jim (exact): "Approve CEA-005 build v01".
Reads the USGS solar CSV, USGS wind CSV and EIA-860M Excel file, and writes data/us_extra.js
(new US records by layer) and a merge report. Changes no existing data file. No AI model.
Usage: python3 tools/cea005_build.py <sources folder> <site folder>
"""
import csv, glob, json, math, os, re, sys, collections
SRC, SITE = sys.argv[1], sys.argv[2]
OUT = os.path.join(SITE, 'data', 'us_extra.js')
REPORT = os.path.join(SITE, 'tasks', 'CEA-005-project-data', 'merge_report.md')

def one(pat):
    f = sorted(glob.glob(os.path.join(SRC, pat)))
    if not f: sys.exit(f'STOPPED: no file matching {pat} in {SRC}')
    return f[-1]
pv_csv, wt_csv, eia_x = one('uspvdb_*.csv'), one('uswtdb_*.csv'), one('*_generator20*.xlsx')
def ver(path, rx):
    m = re.search(rx, os.path.basename(path), re.I); return m.groups() if m else ('?', '?')
pv_v = ver(pv_csv, r'v(\d+)_(\d+)_(\d{8})'); wt_v = ver(wt_csv, r'v(\d+)_(\d+)_(\d{8})')
MONTHS = 'january february march april may june july august september october november december'.split()
em = re.search(r'([a-z]+)_generator(\d{4})', os.path.basename(eia_x).lower())
eia_month = f'{em.group(1).capitalize()} {em.group(2)}' if em else '?'
def d8(s): return f'{MONTHS[int(s[4:6])-1].capitalize()} {s[:4]}'
PV_SRC = f'USGS USPVDB v{pv_v[0]}.{pv_v[1]} ({d8(pv_v[2])})'
WT_SRC = f'USGS USWTDB v{wt_v[0]}.{wt_v[1]} ({d8(wt_v[2])})'
EIA_SRC = f'EIA-860M ({eia_month})'

# ---------- existing Atlas records (read only) ----------
def load_js_array(path):
    txt = open(path, encoding='utf-8').read()
    recs = []
    for m in re.finditer(r'\{[^{}]*?\bname\s*:\s*"([^"]*)"[^{}]*?\blat\s*:\s*(-?[\d.]+)[^{}]*?\blng\s*:\s*(-?[\d.]+)[^{}]*?\}', txt):
        body = m.group(0)
        cap = re.search(r'\bcapacity\s*:\s*([\d.]+)', body)
        ctry = re.search(r'\bcountry\s*:\s*"([^"]*)"', body)
        recs.append(dict(name=m.group(1), lat=float(m.group(2)), lng=float(m.group(3)),
                         cap=float(cap.group(1)) if cap else 0, country=ctry.group(1) if ctry else ''))
    return recs
LAYERS = {'solar': 'solar.js', 'wind': 'wind.js', 'storage': 'storage.js', 'hydro': 'hydro.js',
          'geothermal': 'geothermal.js', 'nuclear': 'nuclear.js'}
existing = {t: [r for r in load_js_array(os.path.join(SITE, 'data', f)) if r['country'] in ('USA', 'United States', 'US')]
            for t, f in LAYERS.items()}
pipe_txt = open(os.path.join(SITE, 'data', 'pipeline.js'), encoding='utf-8').read()
pipeline = []
for m in re.finditer(r"\{id:'[^']*',name:\"([^\"]*)\",country:\"United States\"[^{}]*?lat:(-?[\d.]+),lng:(-?[\d.]+),capacity:([\d.]+),type:'([a-z]+)'", pipe_txt):
    pipeline.append(dict(name=m.group(1), lat=float(m.group(2)), lng=float(m.group(3)), cap=float(m.group(4)), type=m.group(5)))

STOP = set('solar wind farm farms project projects energy center centre power plant park llc inc lp the of station facility pv storage battery bess hybrid'.split())
def norm(n): return ' '.join(w for w in re.sub(r'[^a-z0-9 ]', ' ', n.lower()).split() if w not in STOP)
def km(a, b, c, d):
    p = math.pi / 180; x = (d - b) * p * math.cos((a + c) / 2 * p); y = (c - a) * p
    return 6371 * math.hypot(x, y)
def match(rec, pool):
    nn = norm(rec['name'])
    for e in pool:
        dist = km(rec['lat'], rec['lng'], e['lat'], e['lng'])
        if dist > 10: continue
        ec0 = e.get('cap', e.get('capacity', 0))
        if nn and nn == norm(e['name']) and (not ec0 or not rec['capacity'] or abs(ec0 - rec['capacity']) <= 0.5 * max(ec0, rec['capacity'])): return e, f'same name, {dist:.1f} km'
        ec = e.get('cap', e.get('capacity', 0))
        if dist <= 3 and ec > 0 and rec['capacity'] > 0 and abs(ec - rec['capacity']) <= 0.25 * max(ec, rec['capacity']):
            return e, f'{dist:.1f} km, similar size'
    return None, ''

def r4(x): return round(float(x), 4)
def num(x):
    try: v = float(x); return v if v > -9000 else 0
    except: return 0
def yr(x):
    try: v = int(float(x)); return v if v > 1900 else None
    except: return None
def title(s): return s if any(c.islower() for c in s) else s.title()

new = collections.defaultdict(list); skipped = []; close = []
def add(layer, rec, pools):
    for pname, pool in pools:
        e, why = match(rec, pool)
        if e:
            skipped.append((layer, rec['name'], rec['state'], rec['capacity'], pname, e['name'], why)); return
    new[layer].append(rec)

# ---------- USGS solar ----------
with open(pv_csv, encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        cap = num(row['p_cap_ac']) or num(row['p_cap_dc'])
        rec = dict(name=title(row['p_name'].strip()) or 'Unnamed solar site', country='USA', state=row['p_state'],
                   city=f"{row['p_county']} County, {row['p_state']}" if row['p_county'] else row['p_state'],
                   lat=r4(row['ylat']), lng=r4(row['xlong']), capacity=round(cap, 1), type='utility', year=yr(row['p_year']),
                   status='Operational', src=PV_SRC, stage_src='USGS (built sites)')
        if row.get('p_battery'): rec['note'] = 'Has battery storage'
        add('solar', rec, [('Atlas solar', existing['solar'])])

# ---------- USGS wind, grouped into wind farms ----------
farms = collections.OrderedDict()
with open(wt_csv, encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        key = (row['p_name'].strip(), row['t_state'])
        g = farms.setdefault(key, dict(n=0, lat=0, lng=0, pcap=num(row['p_cap']), tcap=0, year=yr(row['p_year']),
                                        county=row['t_county'], offshore=row['t_offshore'] == '1'))
        g['n'] += 1; g['lat'] += float(row['ylat']); g['lng'] += float(row['xlong']); g['tcap'] += num(row['t_cap'])
for (name, st), g in farms.items():
    cap = g['pcap'] or g['tcap'] / 1000
    rec = dict(name=title(name) or 'Unnamed wind farm', country='USA', state=st,
               city=f"{g['county']}, {st}" if g['county'] else st, lat=r4(g['lat'] / g['n']), lng=r4(g['lng'] / g['n']),
               capacity=round(cap, 1), turbines=g['n'], type='offshore' if g['offshore'] else 'onshore', year=g['year'],
               status='Operational', src=WT_SRC, stage_src='USGS (built sites)')
    add('wind', rec, [('Atlas wind', existing['wind'])])

# ---------- EIA-860M planned units, grouped by plant and layer ----------
TECH = {'Solar Photovoltaic': 'solar', 'Onshore Wind Turbine': 'wind', 'Offshore Wind Turbine': 'wind', 'Batteries': 'storage',
        'Conventional Hydroelectric': 'hydro', 'Hydroelectric Pumped Storage': 'storage', 'Geothermal': 'geothermal', 'Nuclear': 'nuclear'}
LABEL = {'P': 'Planned', 'L': 'Approvals pending', 'T': 'Approved', 'U': 'Under construction (up to 50%)',
         'V': 'Under construction (over 50%)', 'TS': 'Built, testing'}
ORDER = ['P', 'L', 'T', 'U', 'V', 'TS']
# Read the Planned sheet with the standard library only (no openpyxl needed on the Mac)
import zipfile, xml.etree.ElementTree as ET
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
RNS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
def xlsx_rows(path, sheet):
    z = zipfile.ZipFile(path)
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            ss.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    wbx = ET.fromstring(z.read('xl/workbook.xml'))
    rid = [s for s in wbx.find('m:sheets', NS) if s.get('name') == sheet][0].get(RNS)
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    target = [r for r in rels if r.get('Id') == rid][0].get('Target').lstrip('/')
    target = target if target.startswith('xl/') else 'xl/' + target
    def col(ref):
        n = 0
        for ch in ref:
            if ch.isalpha(): n = n * 26 + ord(ch.upper()) - 64
            else: break
        return n - 1
    for ev, el in ET.iterparse(z.open(target)):
        if el.tag == '{%s}row' % NS['m']:
            vals = {}
            for c in el.findall('m:c', NS):
                t = c.get('t'); v = c.find('m:v', NS)
                if t == 'inlineStr':
                    val = ''.join(x.text or '' for x in c.iter('{%s}t' % NS['m']))
                elif v is None: val = None
                elif t == 's': val = ss[int(v.text)]
                elif t in ('str', 'b', 'e'): val = v.text
                else:
                    try: f = float(v.text); val = int(f) if f.is_integer() else f
                    except: val = v.text
                vals[col(c.get('r'))] = val
            el.clear()
            yield [vals.get(i) for i in range(max(vals) + 1)] if vals else []
rows = xlsx_rows(eia_x, 'Planned')
hdr = None
for r in rows:
    if r and r[0] == 'Entity ID': hdr = list(r); break
if not hdr: sys.exit('STOPPED: EIA Planned sheet header not found')
ix = {h: i for i, h in enumerate(hdr)}
plants = collections.OrderedDict(); left_out = collections.Counter()
for r in rows:
    r = list(r) + [None] * (len(hdr) - len(r))
    if not r or r[ix['Plant ID']] in (None, ''): continue
    layer = TECH.get(r[ix['Technology']])
    if not layer: left_out['not clean energy'] += 1; continue
    code = re.match(r'\((\w+)\)', str(r[ix['Status']] or ''))
    code = code.group(1) if code else 'OT'
    if code not in LABEL: left_out[f'status {code}'] += 1; continue
    try: lat, lng = float(r[ix['Latitude']]), float(r[ix['Longitude']])
    except: left_out['no location'] += 1; continue
    k = (r[ix['Plant ID']], layer)
    p = plants.setdefault(k, dict(name=str(r[ix['Plant Name']]).strip(), owner=str(r[ix['Entity Name']] or '').strip(),
                                  state=r[ix['Plant State']], county=r[ix['County']] or '', lat=lat, lng=lng, mw=0, codes=[],
                                  year=None, tech=r[ix['Technology']]))
    p['mw'] += num(r[ix['Nameplate Capacity (MW)']]); p['codes'].append(code)
    y = yr(r[ix['Planned Operation Year']]); p['year'] = max(filter(None, [p['year'], y]), default=None)
for (pid, layer), p in plants.items():
    code = max(p['codes'], key=ORDER.index)            # the most advanced unit
    rec = dict(name=title(p['name']), country='USA', state=p['state'], city=f"{p['county']} County, {p['state']}" if p['county'] else p['state'],
               lat=r4(p['lat']), lng=r4(p['lng']), capacity=round(p['mw'], 1),
               type={'storage': 'pumped hydro' if 'Pumped' in p['tech'] else 'lithium-ion', 'wind': 'offshore' if 'Offshore' in p['tech'] else 'onshore'}.get(layer, 'utility' if layer == 'solar' else p['tech'].lower()),
               year=p['year'], status=LABEL[code], eia_code=code, owner=p['owner'], src=EIA_SRC, stage_src=f'EIA-860M ({eia_month})')
    pools = [('Atlas ' + layer, existing.get(layer, [])), ('Grid queue', [q for q in pipeline if q['type'] == layer])]
    if layer in ('solar', 'wind'):
        pools.append(('USGS ' + layer, new[layer]))
    add(layer, rec, pools)

# ---------- write ----------
for recs in new.values():
    for r in recs:
        for k in [k for k, v in r.items() if v in (None, '')]: del r[k]
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
SRCS = [PV_SRC, WT_SRC, EIA_SRC]
CODE = {v: k for k, v in LABEL.items()}; CODE['Operational'] = 'OP'
DEF_TYPE = {'solar': 'utility', 'wind': 'onshore'}
def pack(layer, r):
    o = [r['name'], r.get('city', r['state']), round(r['lat'], 3), round(r['lng'], 3), r['capacity'], r.get('year') or 0,
         CODE[r['status']], SRCS.index(r['src'])]
    extra = {}
    if r.get('type') and r['type'] != DEF_TYPE.get(layer): extra['t'] = r['type']
    if r.get('turbines'): extra['tb'] = r['turbines']
    if r.get('owner'): extra['o'] = r['owner']
    if r.get('note'): extra['nt'] = r['note']
    if extra: o.append(extra)
    return o
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('// CEA-005: US project records added from public US government data. Built by tools/cea005_build.py; do not edit by hand.\n')
    f.write(f'// Sources: {PV_SRC}; {WT_SRC}; {EIA_SRC}. All public domain; credits in data/about.js.\n')
    f.write('var usExtraMeta = ' + json.dumps({'built': '2026-11-24', 'sources': SRCS, 'counts': {k: len(v) for k, v in sorted(new.items())}}) + ';\n')
    f.write('var usExtraPacked = {\n')
    for i, (layer, recs) in enumerate(sorted(new.items())):
        f.write(f'{layer}:[\n' + ',\n'.join(json.dumps(pack(layer, r), ensure_ascii=False, separators=(',', ':')) for r in recs) + ']' + (',' if i < len(new) - 1 else '') + '\n')
    f.write('};\n')
    f.write('''// Unpack into full records the panels already understand.
var usExtra = (function () {
  var LABEL = {OP: 'Operational', P: 'Planned', L: 'Approvals pending', T: 'Approved', U: 'Under construction (up to 50%)', V: 'Under construction (over 50%)', TS: 'Built, testing'};
  var STAGE = ['USGS (built sites)', 'USGS (built sites)', usExtraMeta.sources[2]];
  var DEF = {solar: 'utility', wind: 'onshore'};
  var out = {};
  Object.keys(usExtraPacked).forEach(function (layer) {
    out[layer] = usExtraPacked[layer].map(function (a) {
      var x = a[8] || {};
      var r = {name: a[0], country: 'USA', city: a[1], lat: a[2], lng: a[3], capacity: a[4], status: LABEL[a[6]],
               type: x.t || DEF[layer] || layer, src: usExtraMeta.sources[a[7]], stage_src: STAGE[a[7]], _us: true};
      if (a[5]) r.year = a[5];
      if (x.tb) r.turbines = x.tb;
      if (x.o) r.owner = x.o;
      if (x.nt) r.note = x.nt;
      return r;
    });
  });
  return out;
})();
''')
size = os.path.getsize(OUT)
with open(REPORT, 'w', encoding='utf-8') as f:
    f.write(f'# CEA-005 merge report (built 2026-11-24)\n\nSources: {PV_SRC}; {WT_SRC}; {EIA_SRC}.\n\n')
    f.write('## Added\n\n| Layer | New records | Existing US records kept |\n|---|---|---|\n')
    for layer in sorted(set(new) | set(existing)):
        f.write(f'| {layer} | {len(new.get(layer, []))} | {len(existing.get(layer, []))} |\n')
    f.write(f'\nGrid-queue (pipeline) US projects checked against: {len(pipeline)}.\n\n')
    f.write('## Left out of EIA\n\n' + ''.join(f'- {k}: {v} units\n' for k, v in left_out.most_common()) + '\n')
    f.write(f'## Skipped as already on the map ({len(skipped)})\n\n| Layer | New record | State | MW | Matched in | Existing record | Why |\n|---|---|---|---|---|---|---|\n')
    for s in skipped: f.write('| ' + ' | '.join(str(x) for x in s) + ' |\n')
print(f'wrote {OUT} ({size/1e6:.2f} MB)')
print('new records: ' + ', '.join(f'{k} {len(v)}' for k, v in sorted(new.items())))
print(f'skipped as duplicates: {len(skipped)} | EIA left out: {sum(left_out.values())} | existing US checked: ' +
      ', '.join(f'{k} {len(v)}' for k, v in existing.items()) + f', grid queue {len(pipeline)}')
