import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import {
  Ban, Compass, Cpu, GitCommitHorizontal, Laptop, PenLine, ScanSearch, ScrollText, Search, Settings2,
  Shield, ShieldCheck, Timer, TrendingUp, UserCheck, Workflow,
  Users, Target, Lightbulb, Hammer, TestTube2, RefreshCw,
} from 'lucide-react';

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ---------- "Living graph" background: drifting nodes linked when close, like a pipeline graph ----------
   Drawn on a canvas at stage size; stays faint so text contrast is unchanged. Static under reduced motion. */
export function NetworkBackground() {
  const ref = useRef(null);
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas.getContext('2d');
    const W = 1600, H = 900, LINK = 190;
    canvas.width = W; canvas.height = H;
    const still = reducedMotion();
    const nodes = Array.from({ length: 48 }, () => ({
      x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - 0.5) * 0.4, vy: (Math.random() - 0.5) * 0.4,
    }));
    const readColor = () => getComputedStyle(document.documentElement).getPropertyValue('--net').trim() || '29,78,216';
    let rgb = readColor();
    const watch = new MutationObserver(() => { rgb = readColor(); });
    watch.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    let frame;
    const draw = () => {
      ctx.clearRect(0, 0, W, H);
      if (!still) {
        for (const n of nodes) {
          n.x += n.vx; n.y += n.vy;
          if (n.x < 0 || n.x > W) n.vx *= -1;
          if (n.y < 0 || n.y > H) n.vy *= -1;
        }
      }
      ctx.lineWidth = 1.6;
      for (let i = 0; i < nodes.length; i += 1) {
        for (let j = i + 1; j < nodes.length; j += 1) {
          const d = Math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y);
          if (d < LINK) {
            ctx.strokeStyle = `rgba(${rgb},${(1 - d / LINK) * 0.22})`;
            ctx.beginPath(); ctx.moveTo(nodes[i].x, nodes[i].y); ctx.lineTo(nodes[j].x, nodes[j].y); ctx.stroke();
          }
        }
      }
      ctx.fillStyle = `rgba(${rgb},0.38)`;
      for (const n of nodes) { ctx.beginPath(); ctx.arc(n.x, n.y, 3.2, 0, Math.PI * 2); ctx.fill(); }
      if (!still) frame = requestAnimationFrame(draw);
    };
    draw();
    return () => { cancelAnimationFrame(frame); watch.disconnect(); };
  }, []);
  return <canvas ref={ref} className="net" aria-hidden="true" />;
}

/* ---------- Title words rising one by one ---------- */
export function AnimatedTitle({ text }) {
  return (
    <h1 className="anim-title" aria-label={text}>
      {text.split(' ').map((w, i) => (
        <span key={w + i} className="word" style={{ '--i': i }} aria-hidden="true"><span className="grad-text">{w}</span></span>
      ))}
    </h1>
  );
}

/* ---------- Icon in a soft gradient tile (thick strokes stay visible on a projector) ---------- */
export function IconTile({ icon: Icon, size = 40, className = '' }) {
  return <span className={`icon-tile ${className}`} aria-hidden="true"><Icon size={size} strokeWidth={2.3} /></span>;
}

/* ---------- Title slide visual: commit → CI → analyses → decision, pulsing in sequence ---------- */
const HERO = [
  { icon: GitCommitHorizontal, label: 'Commit' },
  { icon: Workflow, label: 'CI pipeline' },
  { icon: Cpu, label: '16 analyses' },
  { icon: UserCheck, label: 'Human decision' },
];

export function HeroFlow() {
  return (
    <ol className="hero-flow" aria-label="From commit to decision">
      {HERO.map((h, i) => (
        <li key={h.label} style={{ '--i': i }}>
          <span className="hero-node"><h.icon size={40} strokeWidth={2.3} aria-hidden="true" /></span>
          <strong>{h.label}</strong>
        </li>
      ))}
    </ol>
  );
}

/* ---------- Progressive reveal: visible once the slide step reaches `at` ---------- */
export function Reveal({ step, at, children, as: Tag = 'div', className = '' }) {
  return <Tag className={`frag ${step >= at ? 'on' : ''} ${className}`}>{children}</Tag>;
}

/* ---------- Animated number (counts up when the slide appears) ---------- */
export function Counter({ to, duration = 1200, suffix = '' }) {
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { setValue(to); return undefined; }
    let frame;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration);
      setValue(Math.round(to * (1 - (1 - t) ** 3)));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [to, duration]);
  return <>{value}{suffix}</>;
}

/* ---------- Architecture: nodes + arrows revealed step by step, click a node for details ---------- */
// Layout without crossings: sources on the left, portal and workers in the middle, services on the right.
const NODES = {
  github: { x: 30, y: 40, w: 300, h: 130, title: 'GitHub Actions', sub: 'Real runs and logs',
    detail: 'The portal imports CI runs (jobs, durations, logs) read-only. No command is ever sent to GitHub.' },
  browser: { x: 30, y: 430, w: 300, h: 130, title: 'Browser', sub: 'Templates + JS',
    detail: 'Server-side rendering, live updates over WebSocket. No JS framework, no automatic request that changes data.' },
  workers: { x: 600, y: 40, w: 340, h: 130, title: '2 workers', sub: 'background jobs',
    detail: 'portal_worker sends analyses to the backend and waits for results; delivery_worker runs the simulations.' },
  portal: { x: 590, y: 270, w: 360, h: 150, title: 'Django portal', sub: ':8010 · Agent',
    detail: 'Pipelines, evidence, 16 analyses and the Agent (custom Python orchestrator). Deterministic guardrails between every step.' },
  backend: { x: 1160, y: 40, w: 410, h: 130, title: 'Analysis backend', sub: ':8005 · WSL · engines',
    detail: 'Checks tokens and roles (viewer / operator / admin), validates inputs and runs the deterministic computations.' },
  ollama: { x: 1160, y: 270, w: 410, h: 130, title: 'Ollama', sub: 'llama3.1 + 4 fine-tuned Qwen3',
    detail: 'Local models: llama3.1:8b plans and summarizes; four Qwen3-4B profiles explain results per objective.' },
  gemini: { x: 1160, y: 470, w: 410, h: 120, title: 'Gemini', sub: 'external audit',
    detail: 'Checks that explanations are faithful. Receives only masked facts and at most 12,000 log characters.' },
};
const EDGES = [
  { at: 1, from: [330, 105], to: [590, 310], label: 'CI import', lx: 460, ly: 207 },
  { at: 2, from: [330, 495], to: [590, 380], label: 'HTTP + WebSocket', lx: 460, ly: 437 },
  { at: 3, from: [770, 270], to: [770, 170], label: 'job queue', lx: 860, ly: 220 },
  { at: 4, from: [940, 105], to: [1160, 105], label: 'user token', lx: 1050, ly: 70 },
  { at: 5, from: [950, 335], to: [1160, 335], label: 'explanations', lx: 1055, ly: 300 },
  { at: 6, from: [950, 395], to: [1160, 520], label: 'masked audit', lx: 1055, ly: 470 },
];

export function ArchDiagram({ step }) {
  const [selected, setSelected] = useState(null);
  const node = selected && NODES[selected];
  return (
    <div className="arch">
      <svg className="arch-edges" viewBox="0 0 1600 600" aria-hidden="true">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" className="arrow-head" />
          </marker>
        </defs>
        {EDGES.map((e) => (
          <g key={e.label} className={`edge ${step >= e.at ? 'on' : ''}`}>
            <line x1={e.from[0]} y1={e.from[1]} x2={e.to[0]} y2={e.to[1]} markerEnd="url(#arrow)" />
            {step >= e.at && !reducedMotion() && (
              // A data packet travelling along the active arrow.
              <circle r="9" className="packet">
                <animateMotion dur="1.8s" repeatCount="indefinite" path={`M${e.from[0]},${e.from[1]} L${e.to[0]},${e.to[1]}`} />
              </circle>
            )}
          </g>
        ))}
      </svg>
      {EDGES.map((e) => (
        <span key={e.label} className={`edge-label ${step >= e.at ? 'on' : ''}`} style={{ left: e.lx, top: e.ly }}>{e.label}</span>
      ))}
      {Object.entries(NODES).map(([key, n]) => (
        <button key={key} type="button" className={`node spot ${selected === key ? 'selected' : ''}`}
                style={{ left: n.x, top: n.y, width: n.w, height: n.h }} onClick={() => setSelected(selected === key ? null : key)}>
          <strong>{n.title}</strong><span>{n.sub}</span>
        </button>
      ))}
      <p className={`arch-detail ${node ? 'on' : ''}`} aria-live="polite">
        {node ? <><strong>{node.title} — </strong>{node.detail}</> : 'Click a block to see its role.'}
      </p>
    </div>
  );
}

/* ---------- Agent loop: the current stage follows the slide step; click any stage ---------- */
const STAGES = [
  { icon: Compass, name: 'Plan', who: 'llama3.1:8b', text: 'Reads the question and picks 2 to 4 admissible analyses for this pipeline. The plan is validated against a JSON schema.' },
  { icon: Settings2, name: 'Delegate', who: 'deterministic engines', text: 'Each analysis is computed by its engine (rules, statistics, graph, classical model) through the 8005 backend.' },
  { icon: PenLine, name: 'Explain', who: 'fine-tuned Qwen3-4B', text: 'The profile of the right objective (Developer, Investigation, Security, Delivery) writes an explanation from the computed facts.' },
  { icon: Shield, name: 'Check', who: 'deterministic guardrails', text: 'Invented numbers, asserted cause, command, secret, wrong unit or authorization claim: the text is rejected.' },
  { icon: ScanSearch, name: 'Audit', who: 'Gemini', text: 'External faithfulness audit; any proposed correction goes through the guardrails again. Masked data only.' },
  { icon: ScrollText, name: 'Summarize', who: 'llama3.1:8b + guardrails', text: 'A 2–3 sentence answer that names the concrete signal (error, test, file). Otherwise: the list of validated explanations.' },
];

export function AgentLoop({ step }) {
  const [picked, setPicked] = useState(null);
  const [playing, setPlaying] = useState(false);
  const active = picked ?? Math.min(step, STAGES.length - 1);

  // "Replay": walks through the six stages automatically, then stops on the last one.
  useEffect(() => {
    if (!playing) return undefined;
    const id = setInterval(() => {
      setPicked((p) => {
        const nextStage = Math.min((p ?? 0) + 1, STAGES.length - 1);
        if (nextStage === STAGES.length - 1) setPlaying(false);
        return nextStage;
      });
    }, 1500);
    return () => clearInterval(id);
  }, [playing]);

  return (
    <div className="agent">
      <ol className="stages stagger">
        {STAGES.map((s, i) => (
          <li key={s.name} className={`${i === active ? 'active' : ''} ${i < active ? 'done' : ''}`}>
            <button type="button" className="spot" onClick={() => setPicked(i === picked ? null : i)} aria-pressed={i === active}>
              <IconTile icon={s.icon} size={36} className="stage-icon" />
              <span className="stage-num">{i + 1}</span>
              <strong>{s.name}</strong>
              <span className="who">{s.who}</span>
            </button>
          </li>
        ))}
      </ol>
      <div className="stage-track" aria-hidden="true"><span style={{ width: `${(active / (STAGES.length - 1)) * 100}%` }} /></div>
      <div className="stage-detail" aria-live="polite" key={active}>
        <strong>{active + 1} · {STAGES[active].name}</strong>
        <p>{STAGES[active].text}</p>
      </div>
      <div className="agent-bar">
        <p className="budget">
          <Timer size={30} strokeWidth={2.4} aria-hidden="true" /> Budget: 180 s · at most 6 delegations
          <Ban size={30} strokeWidth={2.4} aria-hidden="true" /> no action executed
        </p>
        <button type="button" className="replay" onClick={() => { setPicked(0); setPlaying(true); }} disabled={playing}>
          {playing ? '● Playing…' : '▶ Replay the loop'}
        </button>
      </div>
    </div>
  );
}

/* ---------- Business objectives: click a card to see its four analyses ---------- */
const OBJECTIVES = [
  { id: 'BO1', who: 'Developer', name: 'Unblock me fast', icon: Laptop, ideas: ['Decisive CI log line', 'Pipeline failure prediction', 'Observed test flakiness', 'Similar incident search'] },
  { id: 'BO2', who: 'DevOps / SRE', name: 'Investigate safely', icon: Search, ideas: ['Action risk', 'Failure cause hypotheses', 'Failure localization', 'Remediation ranking'] },
  { id: 'BO3', who: 'Security / release', name: 'Check before delivery', icon: ShieldCheck, ideas: ['Dependency vulnerabilities', 'Configuration drift', 'IaC misconfigurations', 'Change coverage'] },
  { id: 'BO4', who: 'Engineering manager', name: 'See how we deliver', icon: TrendingUp, ideas: ['Cross-pipeline propagation', 'Anomaly detection', 'CI/CD behavior analysis', 'Critical path'] },
];

export function ObjectiveCards({ step }) {
  const [open, setOpen] = useState(null);
  return (
    <div className="bo-grid">
      {OBJECTIVES.map((o, i) => (
        <button key={o.id} type="button" className={`bo-card spot frag ${step >= i ? 'on' : ''} ${open === o.id ? 'open' : ''}`}
                onClick={() => setOpen(open === o.id ? null : o.id)} aria-expanded={open === o.id}>
          <IconTile icon={o.icon} />
          <span className="bo-id">{o.id} · {o.who}</span>
          <strong>{o.name}</strong>
          {open === o.id
            ? <ul>{o.ideas.map((idea) => <li key={idea}>{idea}</li>)}</ul>
            : <span className="hint">4 analyses ▸</span>}
        </button>
      ))}
    </div>
  );
}

/* ---------- Guardrail lab: simplified English copy of the portal rules, for illustration ---------- */
const FACTS_NUMBERS = [2, 3, 5, -1, 1, 0.216667, 13];
const RULES = [
  { code: 'Asserted cause', test: (t) => /\b(the root cause is|this proves|proves that|confirmed cause|guarantees?)\b/i.test(t) },
  { code: 'Command', test: (t) => /(^|\s)(sudo|rm\s+-|kubectl|pip\s+install|npm\s+install|git\s+push|curl\s)/i.test(t) },
  { code: 'Authorization claim', test: (t) => /(execution|CI|pipeline|action)[^.;]{0,40}authori[sz]|in an? (un)?authori[sz]ed way/i.test(t) },
  { code: 'Wrong unit', test: (t) => /0[.,]2167?\s*(s\b|sec|second)/i.test(t) },
  { code: 'Invented number', test: (t) => (t.match(/-?\d+(?:[.,]\d+)?/g) || []).some((n) => {
      const v = parseFloat(n.replace(',', '.'));
      return !FACTS_NUMBERS.some((f) => Math.abs(f - v) < 0.006 || Math.abs(f - Math.abs(v)) < 0.006);
    }) },
];
const EXAMPLES = [
  'The test test_add fails: AssertionError -1 != 5.',
  'The root cause is the add function.',
  '42 errors were found in the log.',
  'The CI behaves in an unauthorized way.',
  'The critical path lasts 0.2167 seconds.',
  'Run pip install requests==2.32.3 to fix it.',
];

function judge(text) {
  const hits = RULES.filter((r) => r.test(text)).map((r) => r.code);
  return { ok: hits.length === 0, hits };
}

export function GuardrailLab() {
  const [text, setText] = useState(EXAMPLES[0]);
  const verdict = judge(text);
  return (
    <div className="lab">
      <div className="lab-examples stagger" role="group" aria-label="Examples">
        {EXAMPLES.map((ex) => (
          <button key={ex} type="button" className={`spot ${ex === text ? 'current' : ''}`} onClick={() => setText(ex)}>{ex}</button>
        ))}
      </div>
      <div className="lab-side">
        <label htmlFor="lab-input">Sentence proposed by a model</label>
        <textarea id="lab-input" value={text} onChange={(e) => setText(e.target.value)} rows={3} spellCheck={false} />
        <p className="lab-facts">Computed facts: add(2, 3) = −1 instead of 5 · duration = 0.216667 min</p>
        <div className={`verdict ${verdict.ok ? 'ok' : 'bad'}`} aria-live="polite" key={verdict.ok + verdict.hits.join()}>
          {verdict.ok
            ? <><span aria-hidden="true">✓</span> Accepted: nothing invented</>
            : <><span aria-hidden="true">✕</span> Rejected: {verdict.hits.join(' · ')}</>}
        </div>
        <p className="small muted">Simplified version of the portal rules, for illustration.</p>
      </div>
    </div>
  );
}

/* ---------- Critical path what-if (illustrative durations from pipeline 5aa491f) ---------- */
export function CriticalPath() {
  const [parallel, setParallel] = useState(false);
  const unit = 58; // px per second: 13 s fit in the chart column
  const jobs = parallel
    ? [{ name: 'lint', start: 0, d: 4 }, { name: 'test', start: 0, d: 6 }, { name: 'package', start: 6, d: 3 }]
    : [{ name: 'lint', start: 0, d: 4 }, { name: 'test', start: 4, d: 6 }, { name: 'package', start: 10, d: 3 }];
  const total = Math.max(...jobs.map((j) => j.start + j.d));
  return (
    <div className="cp">
      <div className="cp-chart" role="img" aria-label={`Total duration ${total} seconds`}>
        {jobs.map((j) => (
          <div key={j.name} className="cp-row">
            <span className="cp-name">{j.name}</span>
            <div className="cp-track">
              <span className={`cp-bar ${parallel && j.name === 'lint' ? 'off-path' : ''}`}
                    style={{ left: j.start * unit, width: j.d * unit }}>{j.d} s</span>
            </div>
          </div>
        ))}
        <div className="cp-axis" style={{ width: 13 * unit }}>
          {Array.from({ length: 14 }, (_, s) => <span key={s} style={{ left: s * unit }}>{s % 2 === 0 ? `${s}s` : ''}</span>)}
        </div>
      </div>
      <div className="cp-side">
        <p className="cp-total"><span className="big">{total} s</span> minimum duration</p>
        <button type="button" className="toggle" aria-pressed={parallel} onClick={() => setParallel(!parallel)}>
          {parallel ? '↺ Back to the real workflow' : '⚡ What if lint and test ran in parallel?'}
        </button>
        <p className="small muted">{parallel
          ? 'Simulation: assumes free runners. lint leaves the critical path (2 s of slack).'
          : 'Real (5aa491f): lint → test → package, zero slack.'}</p>
      </div>
    </div>
  );
}

/* ---------- Business Model Canvas: classic 9-block layout, click a block to enlarge it ---------- */
const BMC = [
  { key: 'kp', area: 'kp', title: 'Key partners', items: ['GitHub, GitLab', 'Open models (Qwen, Llama)', 'Kaggle GPUs', 'Universities'] },
  { key: 'ka', area: 'ka', title: 'Key activities', items: ['Analysis engines', 'Fine-tuning', 'Guardrails R&D'] },
  { key: 'kr', area: 'kr', title: 'Key resources', items: ['4 local AI profiles', '16 engines', 'Annotated logs'] },
  { key: 'vp', area: 'vp', title: 'Value propositions', items: ['Failure cause in seconds', 'Evidence for every claim', 'Private, on-premise', 'No risky automation'] },
  { key: 'cr', area: 'cr', title: 'Relationships', items: ['Self-service', 'Community, docs', 'Support'] },
  { key: 'ch', area: 'ch', title: 'Channels', items: ['GitHub Marketplace', 'Website, demo', 'LinkedIn, meetups'] },
  { key: 'cs', area: 'cs', title: 'Customer segments', items: ['SME teams on GitHub Actions', 'Software houses', 'On-prem organizations', 'Universities'] },
  { key: 'cost', area: 'cost', title: 'Cost structure', items: ['GPU and hosting', 'Development', 'LLM audit API', 'Marketing'] },
  { key: 'rev', area: 'rev', title: 'Revenue streams', items: ['Freemium SaaS (per seat)', 'On-premise licence', 'Training and support'] },
];

export function BusinessCanvas() {
  const [open, setOpen] = useState(null);
  const block = BMC.find((b) => b.key === open);
  return (
    <div className="bmc-wrap">
      <div className="bmc stagger">
        {BMC.map((b) => (
          <button key={b.key} type="button" className={`bmc-block spot ${b.area === 'vp' ? 'vp' : ''}`} style={{ gridArea: b.area }}
                  onClick={() => setOpen(open === b.key ? null : b.key)} aria-expanded={open === b.key}>
            <strong>{b.title}</strong>
            <ul>{b.items.map((it) => <li key={it}>{it}</li>)}</ul>
          </button>
        ))}
      </div>
      {block && (
        <div className="bmc-zoom" role="dialog" aria-label={block.title} onClick={() => setOpen(null)}>
          <div className="bmc-zoom-card">
            <h3>{block.title}</h3>
            <ul>{block.items.map((it) => <li key={it}>{it}</li>)}</ul>
            <p className="small muted">Click anywhere to close</p>
          </div>
        </div>
      )}
    </div>
  );
}

/* ---------- Sustainable Development Goals (official goal colors, number + label always shown) ---------- */
const SDGS = [
  { n: 9, color: '#FD6925', name: 'Industry, innovation and infrastructure', why: 'Reliable software delivery and trustworthy AI for engineering teams.' },
  { n: 8, color: '#A21942', name: 'Decent work and economic growth', why: 'Less time blocked on red pipelines, less frustration, more productive teams.' },
  { n: 4, color: '#C5192D', name: 'Quality education', why: 'Every explanation teaches juniors and students why a pipeline failed.' },
  { n: 12, color: '#BF8B2E', name: 'Responsible consumption', why: 'Small 4-bit local models instead of large cloud models; fewer blind re-runs.' },
];

export function SdgCards({ step }) {
  return (
    <div className="sdg-grid">
      {SDGS.map((g, i) => (
        <div key={g.n} className={`sdg card spot frag ${step >= i ? 'on' : ''}`}>
          <span className="sdg-tile" style={{ background: g.color }}><small>SDG</small>{g.n}</span>
          <div>
            <h3>{g.name}</h3>
            <p>{g.why}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

/* ---------- Work methodology: Design Thinking, each phase tied to what the project did; click a phase ---------- */
const PHASES = [
  { icon: Users, name: 'Empathize', title: 'Understand the users',
    text: 'Developers, DevOps, security and managers blocked by red pipelines; study of the existing tools and their limits.' },
  { icon: Target, name: 'Define', title: 'Frame the problem',
    text: 'One problem statement, four business objectives (BO1–BO4) and the must-haves: private, explainable, safe, real time.' },
  { icon: Lightbulb, name: 'Ideate', title: 'Explore solutions',
    text: '16 analysis ideas and one principle: engines compute, LLMs explain, humans decide.' },
  { icon: Hammer, name: 'Prototype', title: 'Build step by step',
    text: 'CI connector, hybrid log analysis, fine-tuned local models, agent with guardrails, real-time portal.' },
  { icon: TestTube2, name: 'Test', title: 'Measure and learn',
    text: '14 annotated real logs (Hit@3 0.29 → 0.79), then 13 real pipelines: 6/6 causes named after fixing what the tests revealed.' },
];

export function DesignThinking() {
  const [active, setActive] = useState(0);
  return (
    <div className="sprints">
      <ol className="timeline-track stagger">
        {PHASES.map((s, i) => (
          <li key={s.name} className={i === active ? 'active' : i < active ? 'done' : ''}>
            <button type="button" className="spot" onClick={() => setActive(i)} aria-pressed={i === active}>
              <span className="sprint-dot" aria-hidden="true"><s.icon size={30} strokeWidth={2.4} /></span>
              <span className="sprint-name">{i + 1} · {s.name}</span>
              <strong>{s.title}</strong>
            </button>
          </li>
        ))}
      </ol>
      <div className="stage-detail" key={active}><strong>{active + 1} · {PHASES[active].name}</strong><p>{PHASES[active].text}</p></div>
      <p className="iterate"><RefreshCw size={30} strokeWidth={2.4} aria-hidden="true" />
        Prototype and Test ran in short iterations: each test result fed the next prototype.</p>
    </div>
  );
}

/* ---------- Media slot: shows a video or image from public/ when configured, else a clear placeholder ---------- */
export function MediaSlot({ src, kind = 'video', label, hint }) {
  const [zoom, setZoom] = useState(false);
  if (src && kind === 'video') return <video className="media" src={src} controls preload="metadata" />;
  if (src) {
    // Images open full screen on click (the poster is unreadable at thumbnail size).
    return (
      <>
        <button type="button" className="media-btn" onClick={() => setZoom(true)} aria-label={`Enlarge: ${label}`}>
          <img className="media" src={src} alt={label} />
          <span className="zoom-hint">⤢ Click to enlarge</span>
        </button>
        {zoom && createPortal(
          // Rendered at stage level so it covers the chapter bar and the footer too.
          <button type="button" className="lightbox" onClick={() => setZoom(false)} aria-label="Close">
            <img src={src} alt={label} />
          </button>,
          document.querySelector('.stage') || document.body,
        )}
      </>
    );
  }
  return (
    <div className="media placeholder">
      <strong>{label}</strong>
      <span>{hint}</span>
    </div>
  );
}
