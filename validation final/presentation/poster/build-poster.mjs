// Builds the A2 portrait poster (same identity as the deck) into poster.html, then exports PNG + PDF with Chrome.
// Usage (from validation final/presentation):  node poster/build-poster.mjs
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
  BrainCircuit, CheckCircle2, Cpu, FileText, GitBranch, GitCommitHorizontal, Lock, Puzzle, ShieldCheck, Sparkles,
  TriangleAlert, UserCheck, Workflow, Bot,
} from 'lucide-react';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
const OUT_DIR = HERE;
const PUBLIC = join(ROOT, 'public');
const CHROME = process.env.CHROME || 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
const h = React.createElement;
const icon = (Icon, size = 56) => h(Icon, { size, strokeWidth: 2.2, 'aria-hidden': true });

const font = (weight) => {
  const file = join(ROOT, 'node_modules/@fontsource/atkinson-hyperlegible/files', `atkinson-hyperlegible-latin-${weight}-normal.woff2`);
  return `data:font/woff2;base64,${readFileSync(file).toString('base64')}`;
};

/* ---------------- content ---------------- */
const PAINS = [
  [FileText, 'Long logs', 'The useful line hides in thousands of lines.'],
  [Puzzle, 'Hidden cause', 'The symptom never tells the cause.'],
  [TriangleAlert, 'AI that guesses', 'An LLM alone can invent a cause.'],
];
const FLOW = [
  [GitCommitHorizontal, 'Commit'], [Workflow, 'CI pipeline'], [Cpu, '16 analyses'], [Bot, 'AI agent'], [UserCheck, 'Human decision'],
];
const FEATURES = [
  [BrainCircuit, 'Hybrid AI', 'Deterministic engines compute, LLMs only explain.'],
  [ShieldCheck, 'Guardrails', 'Invented numbers, causes or actions are rejected.'],
  [Lock, 'Private by design', 'Fine-tuned 4-bit models run on your machines.'],
  [UserCheck, 'Advisory agent', 'Plans and explains — never acts on its own.'],
  [GitBranch, 'Traceable', 'Every answer cites its evidence.'],
  [Sparkles, 'One platform', 'Developer · investigation · security · delivery.'],
];
const KPIS = [['6/6', 'real failures correctly named'], ['13', 'real GitHub pipelines evaluated'], ['0.29 → 0.79', 'Hit@3 of the decisive log line'], ['0', 'actions executed by AI']];
const SDGS = [[9, '#FD6925', 'Industry & innovation'], [8, '#A21942', 'Decent work'], [4, '#C5192D', 'Quality education'], [12, '#BF8B2E', 'Responsible consumption']];
const TIERS = [['Community', 'Free', '1 repository · local models'], ['Team', 'Per seat', 'Many repos · AI audit · support'], ['Enterprise', 'Licence', 'On-premise · custom models']];

/* ---------------- layout: simple, one page ---------------- */
const SIMPLE_KPIS = [['6/6', 'real failures correctly named'], ['13', 'real GitHub pipelines tested'], ['0', 'actions executed by AI']];

const Poster = () => h('div', { className: 'poster' },
  h('div', { className: 'bg' }, h('span', { className: 'blob b1' }), h('span', { className: 'blob b2' }), h('span', { className: 'blob b3' })),

  h('header', null,
    h('p', { className: 'eyebrow' }, 'Advanced Data Science Project · 2026'),
    h('h1', null, h('span', { className: 'grad' }, 'Intelligent Delivery Platform')),
    h('p', { className: 'tagline' }, 'Know why your pipeline failed —', h('br'), h('strong', null, 'with evidence, not guesses.'))),

  h('section', { className: 'how' },
    h('ol', { className: 'flow' }, FLOW.map(([I, t], i) => h('li', { key: t, className: i === FLOW.length - 1 ? 'last' : '' },
      h('span', { className: 'node' }, icon(I, 64)), h('strong', null, t)))),
    h('p', { className: 'motto' }, h('span', { className: 'grad' }, 'Engines compute · LLMs explain · humans decide.'))),

  h('section', { className: 'answer card' },
    h('span', { className: 'badge fail' }, '✕ Pipeline failed'),
    h('p', { className: 'quote' }, '“The syntax error reported by the logs is a missing \':\' in a function definition in calculator.py.”'),
    h('p', { className: 'checks' }, icon(CheckCircle2, 40), ' Verified by guardrails · no action executed')),

  h('section', { className: 'kpis' }, SIMPLE_KPIS.map(([v, l]) => h('div', { key: l, className: 'kpi' },
    h('span', { className: 'big grad' }, v), h('span', null, l)))),

  h('footer', null,
    h('span', { className: 'logo' }, h('span', { className: 'grad' }, '◆'), ' IDP'),
    h('span', null, 'Supervisor ', h('strong', null, 'Mohamed Aziz KASSEB'))));

/* ---------------- styles (A2 portrait = 420 × 594 mm = 1587 × 2245 CSS px, one page) ---------------- */
const CSS = `
@font-face { font-family: 'AH'; font-weight: 400; src: url(${font(400)}) format('woff2'); }
@font-face { font-family: 'AH'; font-weight: 700; src: url(${font(700)}) format('woff2'); }
@page { size: 420mm 594mm; margin: 0; }
:root { --ink:#0e1220; --muted:#3a4256; --line:#d3d8e4; --accent:#1d4ed8; --accent2:#6d28d9; --accent3:#0e7490;
  --grad: linear-gradient(100deg, var(--accent), var(--accent2) 60%, var(--accent3));
  --shadow: 0 2px 4px rgba(14,18,32,.06), 0 18px 44px rgba(14,18,32,.10); }
* { box-sizing: border-box; margin: 0; }
html, body { width: 1587px; height: 2245px; overflow: hidden; }
body { font-family: 'AH', Arial, sans-serif; color: var(--ink); background: #f5f6fb; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.poster { position: relative; width: 1587px; height: 2245px; overflow: hidden; padding: 120px 120px 90px;
  display: flex; flex-direction: column; justify-content: space-between; }
.poster > * { flex-shrink: 0; }
.bg { position: absolute; inset: 0; z-index: -1; overflow: hidden;
  background-image: radial-gradient(rgba(14,18,32,.07) 2.5px, transparent 2.5px); background-size: 48px 48px; }
.blob { position: absolute; border-radius: 50%; filter: blur(100px); }
.b1 { width: 1100px; height: 1100px; background: rgba(29,78,216,.18); top: -420px; right: -360px; }
.b2 { width: 950px; height: 950px; background: rgba(109,40,217,.14); top: 1000px; left: -520px; }
.b3 { width: 850px; height: 850px; background: rgba(14,165,233,.12); bottom: -340px; right: -240px; }
.grad { background: var(--grad); -webkit-background-clip: text; background-clip: text; color: transparent; }
.card { background: #fff; border: 2px solid var(--line); border-radius: 36px; box-shadow: var(--shadow); }

header { display: flex; flex-direction: column; gap: 30px; }
.eyebrow { align-self: flex-start; font-size: 30px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--accent);
  background: #e7edff; padding: 12px 30px; border-radius: 999px; }
h1 { font-size: 168px; line-height: .96; letter-spacing: -.03em; font-weight: 700; }
.tagline { font-size: 68px; line-height: 1.18; color: var(--muted); }
.tagline strong { color: var(--ink); }

.how { display: flex; flex-direction: column; gap: 50px; }
.flow { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(5, 1fr); gap: 16px; position: relative; }
.flow::before { content: ''; position: absolute; left: 10%; right: 10%; top: 72px; height: 10px; border-radius: 5px;
  background: repeating-linear-gradient(90deg, var(--accent) 0 30px, transparent 30px 48px); opacity: .5; }
.flow li { display: flex; flex-direction: column; align-items: center; gap: 20px; position: relative; text-align: center; }
.node { width: 150px; height: 150px; border-radius: 42px; display: grid; place-items: center; background: #fff; color: var(--accent);
  border: 5px solid var(--accent); box-shadow: var(--shadow); }
.flow .last .node { background: var(--grad); color: #fff; border-color: transparent; }
.flow strong { font-size: 38px; line-height: 1.15; }
.motto { font-size: 52px; font-weight: 700; text-align: center; white-space: nowrap; }

.answer { padding: 48px 56px; border-left: 16px solid var(--accent2); display: flex; flex-direction: column; align-items: flex-start; gap: 24px; }
.badge { font-size: 32px; font-weight: 700; padding: 10px 24px; border-radius: 999px; }
.badge.fail { color: #b3171a; background: #fde4e4; border: 3px solid #b3171a; }
.quote { font-size: 54px; font-weight: 700; line-height: 1.25; }
.checks { display: inline-flex; align-items: center; gap: 14px; font-size: 36px; font-weight: 700; color: #05704a; }

.kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 30px; }
.kpi { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 12px; }
.kpi .big { font-size: 150px; font-weight: 700; line-height: 1; }
.kpi span:last-child { font-size: 36px; color: var(--muted); line-height: 1.25; max-width: 380px; }

footer { display: flex; justify-content: space-between; align-items: center; font-size: 36px; padding-top: 30px; border-top: 3px solid var(--line); }
.logo { font-size: 56px; font-weight: 700; }
`;

const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>IDP — Poster</title><style>${CSS}</style></head>
<body>${renderToStaticMarkup(h(Poster))}</body></html>`;
const htmlPath = join(OUT_DIR, 'poster.html');
writeFileSync(htmlPath, html);

if (!existsSync(CHROME)) { console.log('poster.html written; Chrome not found, skip PNG/PDF export.'); process.exit(0); }
mkdirSync(PUBLIC, { recursive: true });
const url = pathToFileURL(htmlPath).href;
const common = ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', `--user-data-dir=${join(OUT_DIR, '.chrome-profile')}`];
const png = join(OUT_DIR, 'IDP-poster-A2.png');
execFileSync(CHROME, [...common, '--force-device-scale-factor=2', '--window-size=1587,2245', `--screenshot=${png}`, url], { stdio: 'ignore' });
execFileSync(CHROME, [...common, '--no-pdf-header-footer', `--print-to-pdf=${join(OUT_DIR, 'IDP-poster-A2.pdf')}`, url], { stdio: 'ignore' });
writeFileSync(join(PUBLIC, 'poster.png'), readFileSync(png));   // used by the Marketing slide
console.log('poster.html, IDP-poster-A2.png, IDP-poster-A2.pdf and public/poster.png written');
