"""Build a self-contained marketing dashboard from the snapshot store.

    python build_dashboard.py <data_dir> <out.html>

Reads every snapshot, embeds the data as JSON inside the page, writes one HTML file
with no external dependencies. Works offline and from OneDrive.

Design notes worth keeping:
  * Each metric gets its own small multiple. Impressions run in the thousands and
    engagement rate is a percentage - they can never share an axis.
  * Neutral palette (blue #2a78d6 for series, orange #eb6834 for the selected period),
    validated for contrast and colour-vision deficiency in light and dark. Brand colours
    often FAIL as data marks (too dark or too pale against the surface) - validate first.
  * The period picker selects ANY captured month or quarter. The comparison is a
    separate control, because "which period" and "compared with what" are two questions.
  * Newsletter rates are the volume-weighted average of ALL sends, resends included.
    Initial-sends-only is shown alongside as the like-for-like comparison.
  * Missing data is shown as missing ("not captured"), never as zero.
"""
import sys
import os
import json
import glob
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Product Marketing Dashboard</title><link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,300..700;1,400&display=swap" rel="stylesheet">
<style>
:root{
  --ink:#0b0b0b; --ink-2:#52514e; --ink-3:#77766f;
  --surface:#fcfcfb; --card:#ffffff; --line:#e4e3de; --line-2:#f2f1ed;
  --series:#2a78d6; --series-2:#eb6834; --strong:#0b0b0b; --head:#3a3a37;
  --up:#1d7a3e; --down:#b3361f; --warn-bg:#fff6e0; --warn-line:#eda100;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#97968d;
  --surface:#1a1a19; --card:#222221; --line:#363633; --line-2:#2b2b29;
  --series:#3987e5; --series-2:#d95926; --strong:#ffffff; --head:#3a3a37;
  --up:#6cc28a; --down:#ee8a76; --warn-bg:#2e2716; --warn-line:#c98500;
}}
:root[data-theme="dark"]{
  --ink:#ffffff; --ink-2:#c3c2b7; --ink-3:#97968d;
  --surface:#1a1a19; --card:#222221; --line:#363633; --line-2:#2b2b29;
  --series:#3987e5; --series-2:#d95926; --strong:#ffffff; --head:#3a3a37;
  --up:#6cc28a; --down:#ee8a76; --warn-bg:#2e2716; --warn-line:#c98500;
}
*{box-sizing:border-box}
body{margin:0;background:var(--surface);color:var(--ink);
  font:15px/1.55 system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1200px;margin:0 auto;padding:30px 22px 72px}
h1{font-size:25px;margin:0 0 3px;color:var(--strong);letter-spacing:-.01em}
.sub{color:var(--ink-2);font-size:14px;margin:0 0 22px}
.controls{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:0 0 8px;
  padding:11px 13px;background:var(--card);border:1px solid var(--line);border-radius:10px}
.lbl{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--ink-3)}
button,select{font:inherit;font-size:13px;padding:6px 12px;border-radius:7px;cursor:pointer;
  border:1px solid var(--line);background:var(--card);color:var(--ink-2)}
select{color:var(--ink);font-weight:700;padding-right:26px}
button:hover,select:hover{border-color:var(--series);color:var(--ink)}
button[aria-pressed="true"]{background:var(--series);border-color:var(--series);color:#fff;font-weight:700}
button.icon{padding:6px 10px;font-weight:700}
button:disabled{opacity:.35;cursor:default}
.spacer{flex:1}
h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-3);
  margin:32px 0 11px;font-weight:700}
h3{font-size:14px;margin:20px 0 8px;color:var(--ink)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(196px,1fr));gap:11px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 15px}
.tile .k{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--ink-3)}
.tile .v{font-size:28px;font-weight:700;color:var(--strong);line-height:1.15;margin:4px 0 2px;
  font-variant-numeric:tabular-nums}
.tile .d{font-size:12px;color:var(--ink-2);font-variant-numeric:tabular-nums}
.up{color:var(--up)} .down{color:var(--down)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(266px,1fr));gap:11px}
.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:11px}
.chart{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:13px 13px 7px}
.chart .ct{font-size:13px;font-weight:700;color:var(--ink);margin:0 0 1px}
.chart .cs{font-size:11px;color:var(--ink-3);margin:0 0 7px;font-variant-numeric:tabular-nums}
svg{display:block;width:100%;height:auto;overflow:visible}
.tbl-wrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;font-size:13px;min-width:540px}
th{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#fff;
  background:var(--head);padding:9px 11px;white-space:nowrap;font-weight:700}
th.s{cursor:pointer;user-select:none}
th.s:hover{background:var(--series)}
th.s::after{content:" \2195";opacity:.45}
th.s[aria-sort="descending"]::after{content:" \25BC";opacity:1}
th.s[aria-sort="ascending"]::after{content:" \25B2";opacity:1}
td{padding:8px 11px;border-top:1px solid var(--line-2);vertical-align:middle}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tbody tr:hover td{background:var(--line-2)}
.bar{height:7px;border-radius:4px;background:var(--series);display:block;min-width:3px}
.pill{font-size:11px;padding:2px 8px;border-radius:20px;border:1px solid var(--line);
  color:var(--ink-2);white-space:nowrap}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--series-2);
  margin-left:5px;vertical-align:middle}
.note{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--series-2);
  border-radius:8px;padding:12px 15px;font-size:13px;color:var(--ink-2);margin:13px 0}
.note b{color:var(--ink)}
.note ul{margin:6px 0 0;padding-left:19px} .note li{margin:3px 0}
.empty{padding:32px 18px;text-align:center;color:var(--ink-3);font-size:14px;
  background:var(--card);border:1px dashed var(--line);border-radius:10px}
.tip{position:fixed;pointer-events:none;opacity:0;transition:opacity .1s;z-index:50;
  background:var(--card);border:1px solid var(--line);border-radius:7px;padding:7px 10px;
  font-size:12px;color:var(--ink);box-shadow:0 6px 20px rgba(0,0,0,.16);white-space:nowrap;
  font-variant-numeric:tabular-nums}
.foot{margin-top:38px;padding-top:15px;border-top:1px solid var(--line);
  font-size:12px;color:var(--ink-3)}
.hide{display:none}
.tabs{display:flex;flex-wrap:wrap;gap:4px;margin:14px 0 4px;border-bottom:1px solid var(--line)}
.tabs button{border:none;border-bottom:3px solid transparent;border-radius:0;background:none;
  padding:9px 14px;font-size:14px;color:var(--ink-2)}
.tabs button[aria-selected="true"]{border-bottom-color:var(--series);color:var(--ink);font-weight:700;background:none}
.tabs button:hover{color:var(--ink)}
.intro{font-size:13px;color:var(--ink-2);margin:12px 0 0;max-width:900px}
.demo{background:var(--warn-bg);border:1px solid var(--warn-line);border-radius:10px;padding:10px 14px;
  font-size:13px;color:var(--ink);margin:0 0 16px}
.demo b{font-weight:700}
.big{font-weight:700;color:var(--series)}
.gridf{display:grid;grid-template-columns:repeat(auto-fill,minmax(266px,1fr));gap:11px}
.compact td,.compact th{padding:7px 8px}
.compact table{min-width:820px}
.sub2{display:block;font-size:11px;color:var(--ink-3);font-weight:400}
.badge{font-size:11px;padding:2px 8px;border-radius:20px;background:var(--line-2);color:var(--ink-2);
  margin-left:6px;white-space:nowrap}

/* Val Kushchuk design system override (design-system/tokens.md) */
:root,:root[data-theme="dark"]{--ink:#343844;--ink-2:#494E5F;--ink-3:#63697E;--surface:#FEFEFA;--card:#FFFFFF;--line:#D4D6DD;--line-2:#FFF4EB;--warn-bg:#FFF4EB;--warn-line:#FFD6B2;--series:#494E5F;--series-2:#E39A63;--strong:#343844;--head:#494E5F;--up:#1F7A4D;--down:#B42318;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ink:#343844;--ink-2:#494E5F;--ink-3:#63697E;--surface:#FEFEFA;--card:#FFFFFF;--line:#D4D6DD;--line-2:#FFF4EB;--warn-bg:#FFF4EB;--warn-line:#FFD6B2;--series:#494E5F;--series-2:#E39A63;--strong:#343844;--head:#494E5F;--up:#1F7A4D;--down:#B42318;color-scheme:light}}
body,button,input,select,textarea{font-family:Montserrat, "Segoe UI", "Helvetica Neue", Helvetica, Arial, sans-serif !important}
</style>
</head>
<body>
<div class="wrap">
  <h1>Product marketing dashboard</h1>
  <p class="sub" id="sub"></p>
  <p class="demo" role="note"><b>Sample data.</b> Everything on this page is synthetic: the company, its domain
    (shown as [domain]), catalogue codes, posts and every number are fictional. The method and the dashboard
    reflect real in-house work at an IVD company; the numbers do not.</p>

  <div class="controls">
    <span class="lbl">Period</span>
    <button class="icon" id="prev" title="Previous period">&lsaquo;</button>
    <select id="period"></select>
    <button class="icon" id="next" title="Next period">&rsaquo;</button>
    <span class="lbl" style="margin-left:8px">Compare with</span>
    <select id="cmp">
      <option value="prev">Previous period</option>
      <option value="yoy">Same period last year</option>
    </select>
    <span class="spacer"></span>
    <button id="tbl" aria-pressed="false">Table view</button>
    <button id="thm" aria-pressed="false">Dark</button>
  </div>

  <div class="tabs" role="tablist" id="tabs">
    <button role="tab" data-tab="overall" aria-selected="false">Overall</button>
    <button role="tab" data-tab="impact" aria-selected="true">Promotion impact</button>
    <button role="tab" data-tab="visibility" aria-selected="false">Product visibility</button>
    <button role="tab" data-tab="paware" aria-selected="false">Product awareness</button>
    <button role="tab" data-tab="baware" aria-selected="false">Brand awareness</button>
  </div>

  <div id="body"></div>
  <p class="foot" id="foot"></p>
</div>
<div class="tip" id="tip"></div>

<script>
const DATA = __DATA__;
const S = DATA.snapshots, PM = DATA.product;
const F = n => n === null || n === undefined ? '—' : (typeof n === 'number' ? n.toLocaleString('en-US') : n);
const PC = n => n === null || n === undefined ? '—' : n.toFixed(1) + '%';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const isQ = id => id.includes('Q');
// Reverse-IP tools sometimes return the generic site title for a product page. Fall back
// to a prettified URL slug so the row is identifiable.
function pageName(row) {
  const t = (row.title || '').trim();
  if (t && t.length > 3) return t;
  const slug = (row.page || '').split('/').filter(Boolean).pop() || row.page || '';
  return slug.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}
const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const LONG = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const label = id => isQ(id) ? id.replace('-', ' ') : MON[+id.split('-')[1] - 1] + " '" + id.slice(2, 4);
const labelLong = id => isQ(id) ? id.replace('-', ' ') : LONG[+id.split('-')[1] - 1] + ' ' + id.split('-')[0];

// ---- period arithmetic -----------------------------------------------------
function prevOf(id) {
  if (isQ(id)) { const [y, q] = id.split('-Q').map(Number); return q === 1 ? `${y-1}-Q4` : `${y}-Q${q-1}`; }
  const [y, m] = id.split('-').map(Number);
  return m === 1 ? `${y-1}-12` : `${y}-${String(m-1).padStart(2,'0')}`;
}
const yoyOf = id => isQ(id) ? `${+id.slice(0,4)-1}-Q${id.slice(-1)}` : `${+id.slice(0,4)-1}-${id.slice(5)}`;
const allIds = () => Object.keys(S).sort((a, b) => (isQ(a) - isQ(b)) || a.localeCompare(b));

// ---- metrics ---------------------------------------------------------------
const METRICS = [
  {k:'li_posts', t:'LinkedIn posts',           g:s=>s.linkedin?.posts,               f:F},
  {k:'li_impr',  t:'LinkedIn impressions',     g:s=>s.linkedin?.impressions,         f:F},
  {k:'li_er',    t:'LinkedIn engagement rate', g:s=>s.linkedin?.engagement_rate,     f:v=>v==null?'—':v.toFixed(2)+'%'},
  {k:'li_ipp',   t:'Impressions per post',     g:s=>s.linkedin?.impressions_per_post,f:F},
  {k:'li_react', t:'Reactions',                g:s=>s.linkedin?.reactions,           f:F},
  {k:'li_foll',  t:'Followers gained',         g:s=>s.linkedin?.followers_gained,    f:F},
  {k:'lf_co',    t:'Identified companies',     g:s=>s.leadfeeder?.companies,         f:F},
  {k:'lf_dl',    t:'Companies downloading',    g:s=>s.leadfeeder?.companies_downloading, f:F},
  {k:'lf_dle',   t:'Document downloads',       g:s=>s.leadfeeder?.download_events,   f:F},
  {k:'web_sess', t:'Website sessions',         g:s=>s.website?.sessions,             f:F},
  {k:'nl_open',  t:'Open rate, all sends',     g:s=>s.newsletter?.all_sends?.open,   f:PC},
  {k:'nl_click', t:'Click rate, all sends',    g:s=>s.newsletter?.all_sends?.click,  f:PC},
  {k:'nl_del',   t:'Emails delivered',         g:s=>s.newsletter?.all_sends?.delivered, f:F},
];
METRICS.splice(METRICS.findIndex(m => m.k === 'web_sess') + 1, 0,
  {k:'web_views', t:'Website page views',       g:s=>s.website?.total_views,          f:F},
  {k:'web_dl',    t:'File downloads (GA4)',     g:s=>s.website?.events?.file_download, f:F});
const HERO = ['li_posts','li_impr','lf_co','nl_open'];

// Search Console periods can be partial (Google-side gaps), so search trends are per day.
const perDay = (s, v) => (v == null || !s?.search?.days_covered) ? null : v / s.search.days_covered;
const F1 = v => v == null ? '—' : v.toLocaleString('en-US', {maximumFractionDigits: 1});
const VIS_METRICS = [
  {k:'v_clk',  t:'Product-page search clicks per day',      g:s=>perDay(s, s.search?.product_pages?.clicks),      f:F1},
  {k:'v_imp',  t:'Product-page search impressions per day', g:s=>perDay(s, s.search?.product_pages?.impressions), f:v=>v==null?'—':Math.round(v).toLocaleString('en-US')},
  {k:'v_ctr',  t:'Product-page click-through rate',         g:s=>s.search?.product_pages?.ctr,                    f:v=>v==null?'—':v.toFixed(2)+'%'},
  {k:'v_pos',  t:'Product-page average position (lower is better)', g:s=>s.search?.product_pages?.position,      f:v=>v==null?'—':v.toFixed(1)},
  {k:'v_sclk', t:'All search clicks per day',               g:s=>perDay(s, s.search?.clicks),                     f:F1},
];
const PAW_METRICS = [
  {k:'p_prodco', t:'Companies on product pages', g:s=>PM.per_period?.[s.period]?.companies_on_product_pages, f:F},
  {k:'p_dlco',   t:'Companies downloading',      g:s=>s.leadfeeder?.companies_downloading, f:F},
  {k:'p_dl',     t:'File downloads (GA4)',       g:s=>s.website?.events?.file_download,    f:F},
  {k:'p_views',  t:'Product-page views (GA4)',   g:s=>s.awareness?.product_page_views, f:F},
];
const BRAND_METRICS = [
  {k:'b_clk',  t:'Branded search clicks per day', g:s=>perDay(s, s.search?.brand?.clicks), f:F1},
  {k:'b_shr',  t:'Branded share of search clicks', g:s=>s.search?.brand?.share_of_query_clicks, f:v=>v==null?'—':v.toFixed(1)+'%'},
  {k:'b_ai',   t:'Visits from AI assistants',     g:s=>s.awareness?.ai_sessions, f:F},
  {k:'b_foll', t:'LinkedIn followers gained',     g:s=>s.linkedin?.followers_gained, f:F},
  {k:'b_limp', t:'LinkedIn impressions',          g:s=>s.linkedin?.impressions, f:F},
  {k:'b_newco',t:'Identified companies',          g:s=>s.leadfeeder?.companies, f:F},
];
let tab = 'impact', impArea = null;

// ---- charts ----------------------------------------------------------------
function lineChart(pts, m) {
  const W = 256, H = 74, PL = 4, PR = 4, PT = 10, PB = 16;
  const vals = pts.filter(p => p.v !== null && p.v !== undefined);
  if (!vals.length) return `<div class="cs">no data captured yet</div>`;
  if (vals.length === 1) return `<div class="cs">${esc(vals[0].label)} only: the line starts once a second period is captured</div>`;
  const nums = vals.map(p => p.v), lo = Math.min(...nums, 0), hi = Math.max(...nums), span = (hi - lo) || 1;
  const x = i => PL + (pts.length === 1 ? 0 : i * (W - PL - PR) / (pts.length - 1));
  const y = v => PT + (1 - (v - lo) / span) * (H - PT - PB);
  let d = '', on = false;
  pts.forEach((p, i) => {
    if (p.v === null || p.v === undefined) { on = false; return; }
    d += (on ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(p.v).toFixed(1) + ' '; on = true;
  });
  const seg = pts.map((p, i) => (p.v === null || p.v === undefined) ? null : [x(i), y(p.v)]).filter(Boolean);
  const fi = pts.findIndex(p => p.v != null), li = pts.length - 1 - [...pts].reverse().findIndex(p => p.v != null);
  const gappy = pts.slice(fi, li + 1).some(p => p.v === null || p.v === undefined);
  const area = (seg.length < 2 || gappy) ? '' :
    'M' + seg[0][0].toFixed(1) + ' ' + (H - PB) + ' ' + seg.map(s => 'L' + s[0].toFixed(1) + ' ' + s[1].toFixed(1)).join(' ') +
    ' L' + seg[seg.length-1][0].toFixed(1) + ' ' + (H - PB) + ' Z';
  const dots = pts.map((p, i) => (p.v === null || p.v === undefined) ? '' :
    `<circle cx="${x(i).toFixed(1)}" cy="${y(p.v).toFixed(1)}" r="${p.sel?5:4}"
      fill="${p.sel?'var(--series-2)':'var(--series)'}" stroke="var(--card)" stroke-width="2"
      data-l="${esc(p.label)}" data-v="${esc(m.f(p.v))}" data-t="${esc(m.t)}"/>`).join('');
  const n = pts.length, showTick = (p, i) => n <= 6 || i === 0 || i === n - 1 || (p.sel && i > 2 && i < n - 3);
  const ticks = pts.map((p, i) => !showTick(p, i) ? '' : `<text x="${x(i).toFixed(1)}" y="${H-3}" font-size="9"
      fill="${p.sel?'var(--ink-2)':'var(--ink-3)'}" font-weight="${p.sel?700:400}"
      text-anchor="${i===0?'start':i===pts.length-1?'end':'middle'}">${esc(p.label)}</text>`).join('');
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(m.t)} over time">
    <line x1="${PL}" y1="${H-PB}" x2="${W-PR}" y2="${H-PB}" stroke="var(--line)"/>
    ${area?`<path d="${area}" fill="var(--series)" opacity=".08"/>`:''}
    <path d="${d}" fill="none" stroke="var(--series)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    ${dots}${ticks}</svg>`;
}

function barChart(rows, valKey, fmt) {
  // a bar chart must be ordered by the value it plots, not by whatever order the
  // data arrived in — otherwise a longer bar sits below a shorter one
  rows = [...rows].sort((a, b) => (b[valKey] || 0) - (a[valKey] || 0));
  const W = 400, rowH = 26, PL = 178, PR = 48, H = rows.length * rowH + 6;
  const hi = Math.max(...rows.map(r => r[valKey] || 0), 1);
  return `<svg viewBox="0 0 ${W} ${H}" role="img">` + rows.map((r, i) => {
    const w = Math.max(2, (r[valKey] || 0) / hi * (W - PL - PR));
    const y = i * rowH + 4;
    return `<text x="0" y="${y+12}" font-size="10.5" fill="var(--ink-2)">${esc(String(r.type).slice(0,30))}</text>
      <rect x="${PL}" y="${y+3}" width="${w.toFixed(1)}" height="11" rx="4" fill="var(--series)"
        data-l="${esc(r.type)}" data-v="${esc(fmt(r[valKey]))}" data-t="${esc(r.posts)} posts"/>
      <text x="${PL+w+6}" y="${y+12}" font-size="10.5" fill="var(--ink-2)"
        font-variant-numeric="tabular-nums">${esc(fmt(r[valKey]))}</text>`;
  }).join('') + '</svg>';
}

// ---- sortable tables -------------------------------------------------------
let sortState = {};
function sortTable(id, rows, cols) {
  let st = sortState[id] || {i: cols.findIndex(c => c.def), dir: -1};
  // a column set can change between periods (one column per month shown), so fall back
  // to the default — or the first column — rather than sorting by a column that is gone
  if (!cols[st.i]) st = {i: Math.max(0, cols.findIndex(c => c.def)), dir: -1};
  const c = cols[st.i];
  const r = [...rows].sort((a, b) => {
    const av = c.v(a) ?? -Infinity, bv = c.v(b) ?? -Infinity;
    if (typeof av === 'string' || typeof bv === 'string')
      return -st.dir * String(av).localeCompare(String(bv));
    return st.dir * (av - bv);          // dir -1 => largest first
  });
  const head = cols.map((col, i) => `<th class="s" data-t="${id}" data-i="${i}"
    ${i===st.i?`aria-sort="${st.dir===-1?'descending':'ascending'}"`:''}
    style="${col.n?'text-align:right':''}">${esc(col.h)}</th>`).join('');
  const body = r.map(row => '<tr>' + cols.map(col =>
    `<td class="${col.n?'n':''}">${col.r ? col.r(row) : esc(String(col.v(row) ?? '—'))}</td>`).join('') + '</tr>').join('');
  return `<div class="tbl-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function delta(cur, prev, pp) {
  if (cur == null || prev == null || prev === 0) return '&nbsp;';
  if (pp) { const d = cur - prev; return `<span class="${Math.abs(d)<0.05?'':(d>0?'up':'down')}"><b>${d>=0?'+':''}${d.toFixed(1)} pp</b></span> vs previous`; }
  const p = (cur - prev) / prev * 100;
  return `<span class="${Math.abs(p)<0.05?'':(p>0?'up':'down')}"><b>${p>=0?'+':''}${p.toFixed(1)}%</b></span> vs previous`;
}

// ---- state -----------------------------------------------------------------
let period = null, cmpMode = 'prev', showTable = false, lbScope = 'period';

function render() {
  const cur = period, s = S[cur];
  const cmpId = cmpMode === 'yoy' ? yoyOf(cur) : prevOf(cur);
  const c = S[cmpId];
  const kin = allIds().filter(i => isQ(i) === isQ(cur));
  const box = document.getElementById('body');

  document.getElementById('sub').textContent =
    `${labelLong(cur)} · compared with ${labelLong(cmpId)}${c ? '' : ' (not captured)'}`;

  // hero tiles
  const tiles = HERO.map(k => METRICS.find(m => m.k === k)).map(m => {
    const pp = m.k.startsWith('nl_') && m.k !== 'nl_del';
    const v = m.g(s);
    const foot = v == null
      ? (m.k.startsWith('nl_') ? (s.newsletter && s.newsletter.newsletters === null ? 'not captured yet' : 'no newsletter sent') : 'not captured')
      : (c ? delta(v, m.g(c), pp) : '&nbsp;');
    return `<div class="tile"><div class="k">${esc(m.t)}</div>
      <div class="v">${m.f(v)}</div><div class="d">${foot}</div></div>`;
  }).join('');

  // trends: same granularity as the selected period, current period highlighted
  const charts = METRICS.map(m => {
    const pts = kin.map(id => ({id, label: label(id), v: m.g(S[id]), sel: id === cur}));
    const filled = pts.filter(p => p.v !== null && p.v !== undefined);
    const last = filled[filled.length - 1];
    const stale = last && last.id !== cur;
    return `<div class="chart"><p class="ct">${esc(m.t)}</p>
      <p class="cs">${last ? `${m.f(m.g(s) ?? last.v)}${stale && m.g(s)==null ? ` &middot; ${esc(last.label)} (none since)` : ''}` : '&nbsp;'}</p>
      ${lineChart(pts, m)}</div>`;
  }).join('');

  const tableView = `<div class="tbl-wrap"><table><thead><tr><th>Metric</th>
    ${kin.map(i => `<th class="n">${esc(label(i))}</th>`).join('')}</tr></thead><tbody>
    ${METRICS.map(m => `<tr><td>${esc(m.t)}</td>${kin.map(i =>
      `<td class="n">${m.f(m.g(S[i]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;

  // ---- LinkedIn -----------------------------------------------------------
  const bt = (s.linkedin?.by_type || []).map(t => ({
    ...t, er: t.engagement_rate != null ? t.engagement_rate
          : (t.impressions ? +((t.reactions / t.impressions) * 100).toFixed(2) : null)}));
  const liTypes = bt.length ? `
    <div class="g2">
      <div class="chart"><p class="ct">Average impressions per post</p>
        <p class="cs">by post type</p>${barChart(bt, 'avg_impressions', F)}</div>
      <div class="chart"><p class="ct">Engagement rate</p>
        <p class="cs">reactions + comments + shares as a share of impressions, by post type</p>
        ${barChart(bt, 'er', v => v == null ? '—' : v.toFixed(2) + '%')}</div>
    </div>
    ${sortTable('bt', bt, [
      {h:'Post type', v:r=>r.type},
      {h:'Posts', v:r=>r.posts, n:1},
      {h:'Avg impressions', v:r=>r.avg_impressions, n:1, def:1},
      {h:'Engagement rate', v:r=>r.er, n:1, r:r=>r.er==null?'—':r.er.toFixed(2)+'%'},
      {h:'Avg reactions', v:r=>r.avg_reactions, n:1},
    ])}` : '<div class="empty">No post-type data for this period.</div>';

  const lbRows = (lbScope === 'period'
    ? (s.linkedin?.top_posts || []).map(p => ({...p, period: label(cur)}))
    : allIds().filter(i => !isQ(i)).flatMap(i => (S[i].linkedin?.top_posts || []).map(p => ({...p, period: label(i)}))));
  const posts = sortTable('lb', lbRows, [
    {h:'Post', v:r=>r.summary || r.date, r:r=>esc((r.summary||r.date||'').slice(0,74))},
    {h:'Type', v:r=>r.type, r:r=>`<span class="pill">${esc(r.type||'')}</span>`},
    {h:'Period', v:r=>r.period},
    {h:'Impressions', v:r=>r.impressions, n:1, def:1},
    {h:'Eng. rate', v:r=>r.engagement_rate, n:1, r:r=>r.engagement_rate==null?'—':r.engagement_rate.toFixed(2)+'%'},
    {h:'Reactions', v:r=>r.reactions, n:1},
    {h:'Shares', v:r=>r.shares, n:1},
  ]);

  // ---- product focus ------------------------------------------------------
  const pmP = PM.per_period?.[cur], pmC = PM.per_period?.[cmpId];
  const pmIds = (PM.periods || []).filter(i => isQ(i) === isQ(cur));
  const prodTiles = pmP ? `<div class="tiles">
    <div class="tile"><div class="k">Product posts published</div>
      <div class="v">${F(pmP.product_posts)}${pmP.total_posts?`<span style="font-size:15px;color:var(--ink-3)"> of ${pmP.total_posts}</span>`:''}</div>
      <div class="d">${pmC ? delta(pmP.product_posts, pmC.product_posts) : '&nbsp;'}</div></div>
    <div class="tile"><div class="k">Their impressions</div><div class="v">${F(pmP.product_post_impressions)}</div>
      <div class="d">${pmC ? delta(pmP.product_post_impressions, pmC.product_post_impressions) : '&nbsp;'}</div></div>
    <div class="tile"><div class="k">Companies on product pages</div><div class="v">${F(pmP.companies_on_product_pages)}</div>
      <div class="d">${pmC ? delta(pmP.companies_on_product_pages, pmC.companies_on_product_pages) : '&nbsp;'}</div></div>
    <div class="tile"><div class="k">Document downloads (Leadfeeder)</div><div class="v">${F(pmP.download_events)}</div>
      <div class="d">${pmC ? delta(pmP.download_events, pmC.download_events) : '&nbsp;'}</div></div>
  </div>` : '';

  const topicRows = (PM.topics || []).filter(t => pmIds.some(p => t.by_period[p]));
  const at = pmIds.indexOf(cur), win = pmIds.slice(Math.max(0, (at < 0 ? pmIds.length : at + 1) - 6), at < 0 ? pmIds.length : at + 1);
  // small multiples: the SHAPE of interest per product area, with the periods we published marked
  const spark = t => {
    const W = 256, H = 72, PL = 4, PR = 4, PT = 9, PB = 16, n = pmIds.length;
    const vals = pmIds.map(p => t.by_period[p] ?? null), hi = Math.max(...vals.filter(v => v != null), 1);
    const x = i => PL + (n === 1 ? 0 : i * (W - PL - PR) / (n - 1)), y = v => PT + (1 - v / hi) * (H - PT - PB);
    const d = vals.map((v, i) => v == null ? '' : `${i && vals[i-1] != null ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(' ');
    const dots = pmIds.map((p, i) => vals[i] == null ? '' : t.published_in.includes(p)
      ? `<circle cx="${x(i).toFixed(1)}" cy="${y(vals[i]).toFixed(1)}" r="5" fill="var(--series-2)" stroke="var(--card)" stroke-width="2" data-l="${esc(labelLong(p))}" data-v="${esc(F(vals[i]))} company visits" data-t="we published about ${esc(t.topic)}"/>`
      : `<circle cx="${x(i).toFixed(1)}" cy="${y(vals[i]).toFixed(1)}" r="${p === cur ? 4 : 2.5}" fill="var(--series)" stroke="var(--card)" stroke-width="${p === cur ? 2 : 0}" data-l="${esc(labelLong(p))}" data-v="${esc(F(vals[i]))} company visits" data-t="${esc(t.topic)}"/>`).join('');
    const tk = [0, n - 1].map(i => `<text x="${x(i).toFixed(1)}" y="${H-3}" font-size="9" fill="var(--ink-3)" text-anchor="${i ? 'end' : 'start'}">${esc(label(pmIds[i]))}</text>`).join('');
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(t.topic)}: company visits over time">
      <line x1="${PL}" y1="${H-PB}" x2="${W-PR}" y2="${H-PB}" stroke="var(--line)"/>
      <path d="${d}" fill="none" stroke="var(--series)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>${dots}${tk}</svg>`;
  };
  const sparks = topicRows.length ? `<div class="grid">${topicRows.map(t => `<div class="chart">
      <p class="ct">${esc(t.topic)}</p><p class="cs">${F(t.by_period[cur])} in ${esc(label(cur))} &middot; peak ${F(Math.max(...pmIds.map(p => t.by_period[p] ?? 0)))}</p>
      ${spark(t)}</div>`).join('')}</div>` : '';
  // peak among the periods actually shown — comparing a month against a quarter total
  // would make every row peak at the quarter
  const peakIn = t => pmIds.reduce((best, p) =>
    (t.by_period[p] ?? -1) > (t.by_period[best] ?? -1) ? p : best, pmIds[0]);
  const topicTbl = topicRows.length ? sortTable('pt', topicRows.map(t => ({
      topic: t.topic, published: t.published_in, peak: peakIn(t), cur: t.by_period[cur] ?? null,
      cmp: t.by_period[cmpId] ?? null, ...Object.fromEntries(pmIds.map(p => ['p_' + p, t.by_period[p] ?? null]))})),
    [{h:'Product area', v:r=>r.topic, r:r=>esc(r.topic)},
     ...win.map(p => ({h:label(p), v:r=>r['p_'+p], n:1,
       def: p === cur ? 1 : 0,
       r:r=>`${F(r['p_'+p])}${r.published.includes(p)?'<span class="dot" title="we published about it this period"></span>':''}`})),
     {h:'Peak (all periods)', v:r=>r.peak, r:r=>esc(label(r.peak))}])
    : '<div class="empty">No product topics matched for these periods.</div>';

  // ---- newsletter ---------------------------------------------------------
  const nl = s.newsletter || {}, all = nl.all_sends || {}, ini = nl.initial_sends || {};
  const nlBlock = (all.sends || 0) ? `
    <div class="tiles">
      <div class="tile"><div class="k">Open rate, all sends</div><div class="v">${PC(all.open)}</div>
        <div class="d">${c ? delta(all.open, c.newsletter?.all_sends?.open, true) : '&nbsp;'}</div></div>
      <div class="tile"><div class="k">Click rate, all sends</div><div class="v">${PC(all.click)}</div>
        <div class="d">${c ? delta(all.click, c.newsletter?.all_sends?.click, true) : '&nbsp;'}</div></div>
      <div class="tile"><div class="k">Emails delivered</div><div class="v">${F(all.delivered)}</div>
        <div class="d">${all.sends} send${all.sends===1?'':'s'}</div></div>
      <div class="tile"><div class="k">Initial sends only</div><div class="v">${PC(ini.open)}</div>
        <div class="d">${PC(ini.click)} click &middot; ${ini.sends||0} of ${all.sends}</div></div>
    </div>
    ${sortTable('nl', nl.sends || [], [
      {h:'Sent', v:r=>r.date},
      {h:'Newsletter', v:r=>r.subject, r:r=>esc((r.subject||'').slice(0,68))},
      {h:'Type', v:r=>r.type, r:r=>`<span class="pill">${esc(r.type)}</span>`},
      {h:'Delivered', v:r=>r.delivered, n:1, def:1},
      {h:'Open', v:r=>r.open, n:1, r:r=>PC(r.open)},
      {h:'Click', v:r=>r.click, n:1, r:r=>PC(r.click)},
    ])}`
    : (nl.newsletters === null
      ? `<div class="empty"><b>Newsletter data for ${esc(labelLong(cur))} has not been captured yet.</b><br>
       The email-platform export is still to come; this is missing data, not a zero.</div>`
      : `<div class="empty"><b>No newsletter was sent in ${esc(labelLong(cur))}.</b><br>
       That is a real result, not missing data.</div>`);

  // ---- companies ----------------------------------------------------------
  const lf = s.leadfeeder || {};
  const coBlock = `<div class="g2">
    <div><h3>Product pages by identified companies</h3>
      ${sortTable('pp', (lf.top_product_pages||[]).slice(0,12), [
        {h:'Page', v:r=>pageName(r), r:r=>esc(pageName(r).slice(0,54))},
        {h:'Companies', v:r=>r.companies, n:1, def:1}])}</div>
    <div><h3>News items by identified companies</h3>
      ${sortTable('np', (lf.top_news_pages||[]).slice(0,12), [
        {h:'News item', v:r=>pageName(r), r:r=>esc(pageName(r).slice(0,54))},
        {h:'Companies', v:r=>r.companies, n:1, def:1}])}</div>
  </div>`;

  const gaps = s.gaps || [];
  const gapNote = gaps.length?`<div class="note"><b>Known gaps in ${esc(labelLong(cur))}</b>
      <ul>${gaps.map(g=>`<li>${esc(g)}</li>`).join('')}</ul></div>`:'';

  // generic trend grid / table for any metric list
  const trendGrid = list => list.map(m => {
    const pts = kin.map(id => ({id, label: label(id), v: m.g(S[id]), sel: id === cur}));
    const filled = pts.filter(p => p.v !== null && p.v !== undefined);
    const last = filled[filled.length - 1];
    return `<div class="chart"><p class="ct">${esc(m.t)}</p>
      <p class="cs">${last ? m.f(m.g(s) ?? null) : '&nbsp;'}</p>${lineChart(pts, m)}</div>`;
  }).join('');
  const trendTable = list => `<div class="tbl-wrap"><table><thead><tr><th>Metric</th>
    ${kin.map(i => `<th class="n">${esc(label(i))}</th>`).join('')}</tr></thead><tbody>
    ${list.map(m => `<tr><td>${esc(m.t)}</td>${kin.map(i =>
      `<td class="n">${m.f(m.g(S[i]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  const trends = list => `<h2>Trends across ${isQ(cur)?'quarters':'months'}</h2>
    <div class="${showTable?'hide':'grid'}">${trendGrid(list)}</div>
    <div class="${showTable?'':'hide'}">${trendTable(list)}</div>`;
  const tile = (k, v, d) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d||'&nbsp;'}</div></div>`;

  // ---- search helpers: compare per day when either period is partial ------
  const sr = s.search || {}, csr = (c && c.search) || {};
  const partial = sr.partial || csr.partial;
  const sd = (v, cv) => {
    if (sr.days_covered && c && !csr.days_covered) return `no Search Console data for ${esc(label(cmpId))}`;
    if (v == null || cv == null || !sr.days_covered || !csr.days_covered) return '&nbsp;';
    return partial ? delta(v / sr.days_covered, cv / csr.days_covered).replace('vs previous', 'per day vs previous')
                   : delta(v, cv);
  };
  const posD = (v, cv) => {
    if (v == null || cv == null) return '&nbsp;';
    const d = v - cv;
    return `<span class="${Math.abs(d)<0.05?'':(d<0?'up':'down')}"><b>${d>=0?'+':''}${d.toFixed(1)}</b></span> vs previous (lower is better)`;
  };
  const cov = sr.days_covered ? `<span class="badge">${sr.days_covered} of ${sr.days_in_period} days</span>` : '';
  const noSearch = `<div class="empty"><b>No Search Console data for ${esc(labelLong(cur))}.</b><br>
     Search Console has no data for this period.</div>`;
  const partialNote = sr.partial ? `<div class="note"><b>Partial period.</b> Search Console has
     ${sr.days_covered} of ${sr.days_in_period} days for ${esc(labelLong(cur))}, because of a gap on the provider's side.
     Totals are shown as they are; changes and trends are compared <b>per day</b> so a short month
     does not look like a fall.</div>` : '';

  // ---- Product visibility -------------------------------------------------
  const pp = sr.product_pages || {}, cpp = csr.product_pages || {};
  const visKin = kin.filter(i => S[i].search?.days_covered).filter((i, _, a) => a.indexOf(i) <= a.indexOf(cur) && a.indexOf(i) > a.indexOf(cur) - 6);
  const grpNames = [...new Set(visKin.flatMap(i => (S[i].search?.by_group || []).map(g => g.group)))];
  const gOf = (i, g) => (S[i].search?.by_group || []).find(x => x.group === g) || {};
  const visTbl = grpNames.length ? sortTable('vg', grpNames.map(g => ({
      group: g, pos: gOf(cur, g).position ?? null, impr: gOf(cur, g).impressions ?? null,
      ...Object.fromEntries(visKin.map(i => ['p_' + i, gOf(i, g).clicks ?? null]))})),
    [{h:'Product area', v:r=>r.group},
     ...visKin.map(i => ({h: label(i) + (S[i].search.partial ? ' *' : ''), v:r=>r['p_'+i], n:1, def: i === cur ? 1 : 0})),
     {h:'Impressions ' + label(cur), v:r=>r.impr, n:1, r:r=>F(r.impr)},
     {h:'Avg position ' + label(cur), v:r=>r.pos, n:1, r:r=>r.pos==null?'—':r.pos.toFixed(1)}]) : '';
  const hostTbl = sortTable('vh', sr.all_by_host || [], [
    {h:'Site', v:r=>r.host}, {h:'Clicks', v:r=>r.clicks, n:1, def:1, r:r=>F(r.clicks)},
    {h:'Impressions', v:r=>r.impressions, n:1, r:r=>F(r.impressions)}, {h:'Pages appearing', v:r=>r.pages, n:1}]);
  const topPg = sortTable('vp', (sr.top_product_pages || []).slice(0, 12), [
    {h:'Product page', v:r=>r.page, r:r=>esc(pageName(r).slice(0,60))},
    {h:'Site', v:r=>r.host, r:r=>`<span class="pill">${esc(r.host)}</span>`},
    {h:'Clicks', v:r=>r.clicks, n:1, def:1}, {h:'Impressions', v:r=>r.impressions, n:1, r:r=>F(r.impressions)},
    {h:'Avg position', v:r=>r.position, n:1, r:r=>r.position==null?'—':r.position.toFixed(1)}]);
  const visibility = `
    <p class="intro"><b>Can people find our product pages in Google?</b> Search Console for the company's domain
      property ([domain] and www.). Two different signals, shown side by side: <b>impressions</b> measure
      being <i>seen</i> (awareness reach), <b>clicks</b> measure being <i>chosen</i>. Impressions can jump when
      Google shows a page for off-target searches (patients, not assay developers) that nobody clicks, so
      read them with clicks and position, never alone.</p>
    <h2>${esc(labelLong(cur))}: product pages in search ${cov}</h2>
    ${sr.days_covered ? `${partialNote}<div class="tiles">
      ${tile('Search impressions · seen', F(pp.impressions), sd(pp.impressions, cpp.impressions))}
      ${tile('Search clicks · chosen', F(pp.clicks), sd(pp.clicks, cpp.clicks))}
      ${tile('Click-through rate', pp.ctr==null?'—':pp.ctr.toFixed(2)+'%', '&nbsp;')}
      ${tile('Average position', pp.position==null?'—':pp.position.toFixed(1), posD(pp.position, cpp.position))}
      ${tile('Product pages clicked', F(pp.pages_clicked), `of ${F(pp.pages_appearing)} appearing in search`)}
    </div>
    <h2>Search clicks by product area</h2>
    <div class="note">Product and product-information pages grouped by analyte with the same table as
      the Product awareness tab. A page can belong to more than one area, so rows do not sum.
      * marks a month with missing Search Console days.</div>
    ${visTbl}
    <h2>All search traffic by site</h2>
    <div class="note">Product pages live on www. Google also lists the bare domain as a separate site with
      overlapping pages, which usually means duplicate URLs splitting visibility between them:
      worth checking with whoever runs the website.</div>
    ${hostTbl}
    <h2>Top product pages by search clicks</h2>
    ${topPg}`
    : noSearch}
    ${trends(VIS_METRICS)}`;

  // ---- Product awareness --------------------------------------------------
  const aw = s.awareness || {}, caw = (c && c.awareness) || {};
  const awKin = kin.filter(i => S[i].awareness).filter((i, _, a) => a.indexOf(i) <= a.indexOf(cur) && a.indexOf(i) > a.indexOf(cur) - 6);
  const vgNames = [...new Set(awKin.flatMap(i => (S[i].awareness.product_views_by_group || []).map(g => g.group)))];
  const vOf = (i, g) => ((S[i].awareness?.product_views_by_group || []).find(x => x.group === g) || {}).views ?? null;
  const viewsTbl = vgNames.length ? sortTable('av', vgNames.map(g => ({group: g,
      ...Object.fromEntries(awKin.map(i => ['p_' + i, vOf(i, g)]))})),
    [{h:'Product area', v:r=>r.group}, ...awKin.map(i => ({h: label(i), v:r=>r['p_'+i], n:1, def: i === cur ? 1 : 0, r:r=>F(r['p_'+i])}))]) : '';
  const paware = `
    <p class="intro"><b>Are target companies engaging with our product content?</b> Identified companies
      (Leadfeeder, all company sites), product-page views and file downloads (GA4, main website).</p>
    <h2>${esc(labelLong(cur))} at a glance</h2>
    <div class="tiles">
      ${tile('Companies downloading', F(lf.companies_downloading), c ? delta(lf.companies_downloading, c.leadfeeder?.companies_downloading) : '')}
      ${tile('Product-page views', F(aw.product_page_views), c ? delta(aw.product_page_views, caw.product_page_views) : '')}
      ${tile('File downloads (GA4)', F(s.website?.events?.file_download), c ? delta(s.website?.events?.file_download, c.website?.events?.file_download) : '')}
    </div>
    <h2>Product focus: did talking about products move interest?</h2>
    ${prodTiles}
    <div class="note"><b>How to read this.</b> Each row is a product area we published
      about. The numbers add up the identified companies on each of that area's pages, so a company that
      opens two of its pages counts twice: read them as an index of interest, not a head count. A
      <span class="dot"></span> marks a period when we published about it.
      Rows can share pages, so the columns do not sum.
      This is correlation over ${pmIds.length} period${pmIds.length===1?'':'s'}: other things happened in the same
      weeks, so read it as evidence, not proof. Each small chart has its own scale: compare shapes, not heights.
      The table shows the six periods up to the one selected.
      ${(()=>{const u=[...new Set((PM.unmatched||[]).map(x=>(x.analytes.join(',')||x.cats.join(','))))].filter(Boolean);
        return u.length?`${u.length} thing${u.length===1?'':'s'} we published about could not be matched to a page: ${esc(u.join(', '))}. Catalogue numbers mentioned without naming the analyte.`:'';})()}</div>
    ${sparks}
    <h3>Company visits to each product area's pages</h3>
    ${topicTbl}
    <h2>Product-page views by product area (GA4)</h2>
    <div class="note">Views of /product/ and product-information pages on the main website. The shop's
      product listing page (/product) is excluded because it is not about one product.</div>
    ${viewsTbl || '<div class="empty">No GA4 page data for these periods.</div>'}
    <h2>Product pages by identified companies</h2>
    ${sortTable('pp', (lf.top_product_pages||[]).slice(0,12), [
        {h:'Page', v:r=>pageName(r), r:r=>esc(pageName(r).slice(0,54))},
        {h:'Companies', v:r=>r.companies, n:1, def:1}])}
    ${trends(PAW_METRICS)}`;

  // ---- Brand awareness ----------------------------------------------------
  const br = sr.brand || {}, cbr = csr.brand || {};
  const li = s.linkedin || {};
  const baware = `
    <p class="intro"><b>Do people know the company and look for it by name?</b> Branded Google searches,
      visits referred by AI assistants, LinkedIn reach and followers, and how many companies visit.</p>
    <h2>${esc(labelLong(cur))} at a glance ${cov}</h2>
    ${partialNote}
    <div class="tiles">
      ${tile('Branded search clicks', sr.days_covered ? F(br.clicks) : '—', sr.days_covered ? sd(br.clicks, cbr.clicks) : 'no Search Console data')}
      ${tile('Branded share of search clicks', br.share_of_query_clicks==null?'—':br.share_of_query_clicks.toFixed(1)+'%', 'of clicks on search terms Google reports')}
      ${tile('Visits from AI assistants', F(aw.ai_sessions), c ? delta(aw.ai_sessions, caw.ai_sessions) : '')}
      ${tile('LinkedIn followers gained', F(li.followers_gained), li.followers_total ? `total ${F(li.followers_total)}` : 'not captured')}
      ${tile('LinkedIn impressions', F(li.impressions), c ? delta(li.impressions, c.linkedin?.impressions) : '')}
    </div>
    <div class="g2">
      <div><h3>Branded search terms</h3>${(br.top_queries||[]).length ? sortTable('bq', br.top_queries, [
        {h:'Search term', v:r=>r.query}, {h:'Clicks', v:r=>r.clicks, n:1, def:1}, {h:'Impressions', v:r=>r.impressions, n:1}])
        : '<div class="empty">No branded search data for this period.</div>'}</div>
      <div><h3>AI assistants sending visitors</h3>${(aw.ai_by_source||[]).length ? sortTable('ba', aw.ai_by_source, [
        {h:'Assistant', v:r=>r.source}, {h:'Sessions', v:r=>r.sessions, n:1, def:1}, {h:'Engaged', v:r=>r.engaged, n:1}])
        : '<div class="empty">No AI-assistant visits recorded.</div>'}</div>
    </div>
    <div class="note"><b>Deliberately not used as brand metrics.</b>
      <ul><li><b>Direct traffic</b>: easily inflated by bots (in this sample, about 2,000 extra low-engagement sessions in Nov–Dec 2025), so it cannot be read as people typing the address.</li>
      <li><b>Third-party authority scores</b>: no consistent monthly series, and they measure links, not awareness.</li>
      <li>AI visits are counted by <b>source</b> (chatgpt.com, perplexity.ai, gemini, copilot, claude.ai…) because GA4's own "AI Assistant" channel is recent and earlier visits sit in Referral.</li></ul></div>
    ${trends(BRAND_METRICS)}`;

  // ---- Overall ------------------------------------------------------------
  const w = s.website || {};
  const overall = `
    <h2>${esc(labelLong(cur))} at a glance</h2>
    <div class="tiles">${tiles}</div>

    <h2>Website</h2>
    ${w.sessions != null ? `<div class="tiles">
      ${tile('Sessions', F(w.sessions), c ? delta(w.sessions, c.website?.sessions) : '')}
      ${tile('Page views', F(w.total_views), c ? delta(w.total_views, c.website?.total_views) : '')}
      ${tile('Engagement rate', w.engagement_rate==null?'—':w.engagement_rate.toFixed(1)+'%', '&nbsp;')}
      ${tile('File downloads', F(w.events?.file_download), c ? delta(w.events?.file_download, c.website?.events?.file_download) : '')}
    </div>` : '<div class="empty">No website data for this period.</div>'}

    <h2>LinkedIn</h2>
    ${liTypes}
    <h3 style="display:flex;align-items:center;gap:10px">Posts
      <button id="lbs" aria-pressed="${lbScope==='all'}" style="font-size:12px;padding:4px 10px">All months</button></h3>
    ${posts}

    <h2>E-newsletter</h2>
    ${nlBlock}

    <h2>Identified companies</h2>
    ${coBlock}

    ${trends(METRICS)}`;


  // ---- Promotion impact ---------------------------------------------------
  const IM = DATA.impact || {areas: {}, scorecard: [], months: []};
  const IMP = [
    {k:'browse',   t:'Companies browsing its pages',  grp:'Engagement', f:F, d:'company visits to the area\'s product pages (Leadfeeder)'},
    {k:'download', t:'Companies downloading its documents', grp:'Engagement', f:F, d:'distinct companies (Leadfeeder)'},
    {k:'impr',     t:'Google impressions per day · seen',  grp:'Awareness', f:F1, d:'the area\'s product pages (Search Console)'},
    {k:'clicks',   t:'Google clicks per day · chosen',     grp:'Awareness', f:v=>v==null?'—':v.toFixed(1), d:'the area\'s product pages (Search Console)'},
    {k:'views',    t:'Product-page views',                 grp:'Awareness', f:F, d:'the area\'s product pages (GA4)'},
  ];
  const areaNames = Object.keys(IM.areas).sort((a, b) => a.localeCompare(b));
  if (!impArea || !IM.areas[impArea]) {
    const best = [...IM.scorecard].sort((a, b) => ((b.lift.browse?.excess ?? -1e9) - (a.lift.browse?.excess ?? -1e9)))[0];
    impArea = best ? best.area : areaNames[0];
  }
  const liftCell = l => {
    if (!l) return '—';
    if (l.new) return '<span class="big">new</span><span class="sub2">page launched</span>';
    const e = l.excess ?? l.pct, strong = Math.abs(e) >= 100;
    return `<span class="${strong ? 'big' : ''}">${e >= 0 ? '+' : ''}${e} pp</span>` +
      `<span class="sub2">own ${l.pct >= 0 ? '+' : ''}${l.pct}% · site ${l.site_pct >= 0 ? '+' : ''}${l.site_pct}%</span>`;
  };
  const liftVal = l => !l ? null : (l.new ? 1e6 : (l.excess ?? l.pct));
  const scoreTbl = IM.scorecard.length ? sortTable('sc', IM.scorecard, [
    {h:'Month', v:r=>+r.period.replace('-', ''), r:r=>esc(label(r.period)), def:1},
    {h:'Promotion', v:r=>r.area, r:r=>`<b>${esc(r.area)}</b><span class="sub2">${esc((r.what||'').slice(0,52))}</span>`},
    ...IMP.map((m, i) => ({h:['Browsing','Downloading','Impressions','Clicks','Page views'][i],
      v:r=>liftVal(r.lift[m.k]), n:1, r:r=>liftCell(r.lift[m.k])})),
  ]) : '<div class="empty">No promotions matched to product pages yet.</div>';

  const ims = IM.months, A = IM.areas[impArea] || {series:{}, promos:[]};
  const promoSpark = (m) => {
    const W = 256, H = 78, PL = 4, PR = 4, PT = 9, PB = 16, n = ims.length, ser = A.series[m.k] || {};
    const vals = ims.map(p => ser[p] ?? null), hi = Math.max(...vals.filter(v => v != null), 1);
    const x = i => PL + (n === 1 ? 0 : i * (W - PL - PR) / (n - 1)), y = v => PT + (1 - v / hi) * (H - PT - PB);
    const d = vals.map((v, i) => v == null ? '' : `${i && vals[i-1] != null ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(' ');
    const dots = ims.map((p, i) => vals[i] == null ? '' : A.promos.includes(p)
      ? `<circle cx="${x(i).toFixed(1)}" cy="${y(vals[i]).toFixed(1)}" r="5" fill="var(--series-2)" stroke="var(--card)" stroke-width="2" data-l="${esc(labelLong(p))}" data-v="${esc(m.f(vals[i]))}" data-t="promoted: ${esc(impArea)}"/>`
      : `<circle cx="${x(i).toFixed(1)}" cy="${y(vals[i]).toFixed(1)}" r="2.5" fill="var(--series)" data-l="${esc(labelLong(p))}" data-v="${esc(m.f(vals[i]))}" data-t="${esc(m.t)}"/>`).join('');
    const tk = [0, n - 1].map(i => `<text x="${x(i).toFixed(1)}" y="${H-3}" font-size="9" fill="var(--ink-3)" text-anchor="${i ? 'end' : 'start'}">${esc(label(ims[i]))}</text>`).join('');
    return `<div class="chart"><p class="ct">${esc(m.t)}</p><p class="cs">${esc(m.d)}</p>
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(impArea)}: ${esc(m.t)} by month">
      <line x1="${PL}" y1="${H-PB}" x2="${W-PR}" y2="${H-PB}" stroke="var(--line)"/>
      <path d="${d}" fill="none" stroke="var(--series)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>${dots}${tk}</svg></div>`;
  };
  const impactTab = `
    <p class="intro"><b>When we promote a product, what do we get back?</b> Two kinds of output, for the
      product area we promoted: <b>engagement</b> (companies browsing its product pages and downloading its
      documents) and <b>awareness</b> (being seen and chosen in Google, and people viewing its product pages).
      Monthly view, independent of the period picker.</p>
    <h2>Promotion scorecard</h2>
    <div class="note"><b>How to read it.</b> Each row is one promotion: a launch, post or news item about a
      product area. The big number is the change in percentage points <b>above the site trend</b>: the area's own
      change (peak of the promotion month and the month after, against the three months before) minus the same
      change for all product pages together. Subtracting the site trend stops seasonality and trade-fair months
      reading as impact. Underneath: the area's own change and the site's. Engagement = browsing and downloading
      companies; awareness = Google impressions (seen) and clicks (chosen) per day, and product-page views. Correlation, not proof.
      ${IM.months.some(m => (S[m].gaps||[]).some(g => /patient searches/.test(g))) ? 'From May 2026 the site-wide impressions are inflated by patient searches, which drags "above trend" for impressions down in those months.' : ''}</div>
    <div class="compact">${scoreTbl}</div>
    <h2 style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">Outputs over time for
      <select id="impArea">${areaNames.map(a => `<option value="${esc(a)}" ${a===impArea?'selected':''}>${esc(a)}</option>`).join('')}</select></h2>
    <div class="note">An orange dot marks a month we promoted <b>${esc(impArea)}</b>. Each chart has its own scale: compare shapes, not heights.</div>
    <h3>Engagement output</h3>
    <div class="gridf">${IMP.filter(m => m.grp === 'Engagement').map(promoSpark).join('')}</div>
    <h3>Awareness output</h3>
    <div class="gridf">${IMP.filter(m => m.grp === 'Awareness').map(promoSpark).join('')}</div>`;

  box.innerHTML = ({overall, impact: impactTab, visibility, paware, baware})[tab] + (tab === 'impact' ? '' : gapNote);
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.tab === tab)));

  wire();
}

function wire() {
  const tip = document.getElementById('tip');
  document.querySelectorAll('[data-l]').forEach(el => {
    el.addEventListener('mouseenter', () => {
      tip.innerHTML = `<b>${esc(el.dataset.v)}</b> · ${esc(el.dataset.l)}<br>${esc(el.dataset.t)}`;
      tip.style.opacity = 1;
    });
    el.addEventListener('mousemove', e => {
      tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 10) + 'px';
      tip.style.top = (e.clientY - tip.offsetHeight - 12) + 'px';
    });
    el.addEventListener('mouseleave', () => { tip.style.opacity = 0; });
  });
  document.querySelectorAll('th.s').forEach(th => th.onclick = () => {
    const id = th.dataset.t, i = +th.dataset.i, st = sortState[id];
    sortState[id] = (st && st.i === i) ? {i, dir: -st.dir} : {i, dir: -1};
    render();
  });
  const ia = document.getElementById('impArea');
  if (ia) ia.onchange = e => { impArea = e.target.value; render(); };
  const b = document.getElementById('lbs');
  if (b) b.onclick = () => { lbScope = lbScope === 'period' ? 'all' : 'period'; render(); };
}

function buildPicker() {
  const sel = document.getElementById('period');
  const ids = allIds();
  const months = ids.filter(i => !isQ(i)), quarters = ids.filter(isQ);
  sel.innerHTML =
    (months.length ? `<optgroup label="Months">${months.slice().reverse().map(i =>
      `<option value="${i}">${labelLong(i)}</option>`).join('')}</optgroup>` : '') +
    (quarters.length ? `<optgroup label="Quarters">${quarters.slice().reverse().map(i =>
      `<option value="${i}">${labelLong(i)}</option>`).join('')}</optgroup>` : '');
  sel.value = period;
  const kin = ids.filter(i => isQ(i) === isQ(period));
  const at = kin.indexOf(period);
  document.getElementById('prev').disabled = at <= 0;
  document.getElementById('next').disabled = at >= kin.length - 1;
}

function step(d) {
  const kin = allIds().filter(i => isQ(i) === isQ(period));
  const at = kin.indexOf(period) + d;
  if (at >= 0 && at < kin.length) { period = kin[at]; buildPicker(); render(); }
}

period = allIds().filter(i => !isQ(i)).pop() || allIds().pop();
buildPicker();
document.getElementById('period').onchange = e => { period = e.target.value; buildPicker(); render(); };
document.getElementById('prev').onclick = () => step(-1);
document.getElementById('next').onclick = () => step(1);
document.querySelectorAll('#tabs button').forEach(b => b.onclick = () => { tab = b.dataset.tab; render(); });
document.getElementById('cmp').onchange = e => { cmpMode = e.target.value; render(); };
document.getElementById('tbl').onclick = e => {
  showTable = !showTable; e.target.setAttribute('aria-pressed', String(showTable)); render();
};
document.getElementById('thm').onclick = e => {
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  document.documentElement.setAttribute('data-theme', dark ? 'light' : 'dark');
  e.target.setAttribute('aria-pressed', String(!dark));
  e.target.textContent = dark ? 'Dark' : 'Light';
};
document.getElementById('foot').textContent =
  'SYNTHETIC SAMPLE DATA: company, domain, codes and numbers are fictional. ' +
  'Sources modelled: Buffer (LinkedIn), GA4 (main website), Google Search Console (domain property), Leadfeeder (all company sites), email platform (newsletter). ' +
  'GA4 and Leadfeeder cover different sites and do not reconcile. Newsletter rates are the volume-weighted ' +
  'average of all sends, resends included. Method and counting rules: docs/ in the repository. Built ' + DATA.built + '.';
render();
</script>
</body>
</html>'''


IMPACT_METRICS = ('browse', 'download', 'impr', 'clicks', 'views')


def _find(rows, key, name, field):
    for r in rows or []:
        if r.get(key) == name:
            return r.get(field)
    return None


def impact(snaps, product):
    """Promotion impact: for every product area we promoted, five monthly outputs.

    Engagement: companies browsing the area's pages, companies downloading its documents.
    Awareness:  Google impressions per day (seen), Google clicks per day (chosen),
                product-page views.
    Search figures are per day because Search Console periods can be partial.

    The scorecard compares the PEAK of the promotion month and the month after with the
    average of the three months before, then subtracts the same change for all product
    pages together (the site trend), so seasonality does not read as impact.
    Correlation, not proof.
    """
    months = sorted(i for i in snaps if 'Q' not in i)
    areas, scorecard = {}, []

    # Site-wide control series: the same five outputs for ALL product pages. Seasonality,
    # trade fairs and site-wide trends move every area at once; subtracting the site's own
    # change isolates what moved in the promoted area only.
    def per_day(s, v):
        dc = (s.get('search') or {}).get('days_covered')
        return round(v / dc, 2) if dc and v is not None else None
    site = {k: {} for k in IMPACT_METRICS}
    for m in months:
        s = snaps[m]
        lf, pp = s.get('leadfeeder') or {}, (s.get('search') or {}).get('product_pages') or {}
        site['browse'][m] = _find(lf.get('sections'), 'section', 'product', 'companies')
        site['download'][m] = lf.get('companies_downloading')
        site['impr'][m] = per_day(s, pp.get('impressions'))
        site['clicks'][m] = per_day(s, pp.get('clicks'))
        site['views'][m] = (s.get('awareness') or {}).get('product_page_views')

    def lift(series, i):
        base_vals = [series[m] for m in months[max(0, i - 3):i] if series[m] is not None]
        after = [series[m] for m in months[i:i + 2] if series[m] is not None]
        if not base_vals or not after:
            return None
        base, peak = sum(base_vals) / len(base_vals), max(after)
        return {'base': round(base, 2), 'peak': peak, 'new': base == 0 and peak > 0,
                'pct': round((peak - base) / base * 100) if base > 0 else None}
    for t in product.get('topics', []):
        if len(t.get('analytes') or []) != 1:
            continue
        a = t['topic']
        ser = {k: {} for k in IMPACT_METRICS}
        for m in months:
            s = snaps[m]
            sr = s.get('search') or {}
            dc = sr.get('days_covered')
            ser['browse'][m] = t['by_period'].get(m)
            dl = _find((s.get('leadfeeder') or {}).get('downloads_by_area'), 'area', a, 'companies')
            ser['download'][m] = dl if dl is not None else 0
            gi = _find(sr.get('by_group'), 'group', a, 'impressions')
            gc = _find(sr.get('by_group'), 'group', a, 'clicks')
            ser['impr'][m] = round((gi or 0) / dc, 1) if dc else None
            ser['clicks'][m] = round((gc or 0) / dc, 2) if dc else None
            v = _find((s.get('awareness') or {}).get('product_views_by_group'), 'group', a, 'views')
            ser['views'][m] = v if v is not None else 0
        promos = [p for p in t.get('published_in', []) if 'Q' not in p]
        areas[a] = {'series': ser, 'promos': promos}
        for p in promos:
            i = months.index(p)
            if i < 1:
                continue
            what = next((it['label'] for it in t.get('items', []) if (it.get('date') or '').startswith(p)), None) \
                or next((it['label'] for it in t.get('items', []) if it.get('source') == 'News item'), '')
            row = {'area': a, 'period': p, 'what': what, 'lift': {}}
            for k in IMPACT_METRICS:
                own, ctl = lift(ser[k], i), lift(site[k], i)
                if own and ctl and own['pct'] is not None and ctl['pct'] is not None:
                    own['site_pct'] = ctl['pct']
                    own['excess'] = own['pct'] - ctl['pct']     # percentage points above the site trend
                row['lift'][k] = own
            scorecard.append(row)
    scorecard.sort(key=lambda r: r['period'], reverse=True)
    return {'months': months, 'areas': areas, 'site': site, 'scorecard': scorecard}


def build(data_dir, out_path):
    import product_match
    snaps = {}
    for p in sorted(glob.glob(os.path.join(data_dir, '*.json'))):
        name = os.path.basename(p)[:-5]
        if name.startswith('_'):
            continue
        with open(p, encoding='utf-8') as f:
            snaps[name] = json.load(f)

    months = [i for i in sorted(snaps) if 'Q' not in i]
    quarters = [i for i in sorted(snaps) if 'Q' in i]
    product = product_match.build(data_dir, months + quarters) if snaps else {}

    # trim the deep page lists out of the embedded payload — the renderer only shows
    # the top rows, and product matching already ran server-side
    slim = json.loads(json.dumps(snaps))
    for s in slim.values():
        lf = s.get('leadfeeder') or {}
        for k, n in (('top_product_pages', 14), ('top_category_pages', 12),
                     ('top_news_pages', 14), ('top_resource_pages', 10)):
            if k in lf:
                lf[k] = lf[k][:n]
        w = s.get('website') or {}
        w.pop('daily', None)
        for k in ('landing_pages', 'pages', 'top_source_medium'):
            if k in w:
                w[k] = w[k][:15]

    payload = {'snapshots': slim, 'product': product, 'impact': impact(snaps, product),
               'built': datetime.date.today().strftime('%d %B %Y')}
    html = TEMPLATE.replace('__DATA__', json.dumps(payload, ensure_ascii=False))
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)
    return out_path, len(snaps)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    p, n = build(sys.argv[1], sys.argv[2])
    print('wrote %s from %d snapshots (%.0f KB)' % (p, n, os.path.getsize(p) / 1024))
