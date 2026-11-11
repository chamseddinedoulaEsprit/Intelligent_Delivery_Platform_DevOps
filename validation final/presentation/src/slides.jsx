import {
  Activity, Bot, BookOpen, Maximize2, Boxes, BrainCircuit, CheckCircle2, Cog, Eye, FlaskConical, Github, GitBranch, Lock, Megaphone,
  MessageSquareText, MonitorSmartphone, Rocket, ShieldCheck, Sparkles, TestTube2, TriangleAlert, UserCheck, Workflow, XCircle, Zap,
} from 'lucide-react';
import { TALK } from './config.js';
import {
  AgentLoop, AnimatedTitle, ArchDiagram, BusinessCanvas, Counter, GuardrailLab, HeroFlow, IconTile, MediaSlot,
  DesignThinking, ObjectiveCards, Reveal, SdgCards,
} from './components.jsx';

/* Chapters shown in the top bar (clickable), in the order required by the defense plan. */
export const SECTIONS = [
  { id: 'context', label: 'Context' },
  { id: 'needs', label: 'Needs' },
  { id: 'existing', label: 'Existing solutions' },
  { id: 'problem', label: 'Problem' },
  { id: 'solution', label: 'Solution' },
  { id: 'innovation', label: 'Innovation' },
  { id: 'bmc', label: 'BMC' },
  { id: 'sdg', label: 'SDGs' },
  { id: 'method', label: 'Methodology' },
  { id: 'architecture', label: 'Architecture' },
  { id: 'outputs', label: 'Outputs' },
  { id: 'marketing', label: 'Marketing' },
  { id: 'demo', label: 'Demo' },
  { id: 'conclusion', label: 'Conclusion' },
];

/* Each slide: id, section, title, steps (extra reveals), notes (speaker), render({ step }). */
export const slides = [
  {
    id: 'title', title: 'Title', layout: 'title',
    notes: 'Open with the tagline. Then: context, needs, market, our solution, business, results, demo.',
    render: ({ fullscreen }) => (
      <div className="title-slide">
        <div className="title-main">
          <p className="eyebrow">{TALK.course}</p>
          <AnimatedTitle text={TALK.title} />
          <p className="tagline">{TALK.tagline}</p>
          <p className="supervisor"><span className="muted">Supervisor</span> <strong>{TALK.supervisor}</strong></p>
          {fullscreen && !fullscreen.active && (
            <button type="button" className="start-fs" onClick={fullscreen.toggle}>
              <Maximize2 size={30} strokeWidth={2.4} aria-hidden="true" /> Start in full screen
            </button>
          )}
        </div>
        <HeroFlow />
      </div>
    ),
  },

  /* 1 · Project context */
  {
    id: 'context', section: 'context', title: 'CI/CD runs every team — and fails every day', steps: 3,
    notes: 'Every commit triggers a pipeline. When it turns red, someone has to read logs. AI assistants arrive, but can be wrong.',
    render: ({ step }) => (
      <div className="cols-3">
        <Reveal step={step} at={1} className="card spot big-card">
          <IconTile icon={Workflow} />
          <h3>Pipelines everywhere</h3>
          <p>Every commit triggers builds, tests and packaging before delivery.</p>
        </Reveal>
        <Reveal step={step} at={2} className="card spot big-card">
          <IconTile icon={TriangleAlert} className="warn-tile" />
          <h3>Red builds block teams</h3>
          <p>Wrong test, missing dependency, syntax error, missing file: the cause hides in long logs.</p>
        </Reveal>
        <Reveal step={step} at={3} className="card spot big-card accent-card">
          <IconTile icon={Bot} />
          <h3>AI enters DevOps</h3>
          <p>Assistants explain failures — but an LLM alone can invent a cause or suggest a risky action.</p>
        </Reveal>
      </div>
    ),
  },

  /* 2 · Needs analysis */
  {
    id: 'needs', section: 'needs', title: 'Needs analysis: four users, four objectives', steps: 3,
    notes: 'Each card is a persona and its business objective. Click a card to show the 4 analyses that answer it. Then read the non-functional needs.',
    render: ({ step }) => (
      <>
        <ObjectiveCards step={step} />
        <div className="nfr stagger" aria-label="Non-functional needs">
          <span className="nfr-label">Also required</span>
          <span className="chip"><Lock size={26} strokeWidth={2.4} aria-hidden="true" /> Private (local models)</span>
          <span className="chip"><Eye size={26} strokeWidth={2.4} aria-hidden="true" /> Explainable, with evidence</span>
          <span className="chip"><ShieldCheck size={26} strokeWidth={2.4} aria-hidden="true" /> Safe: no automatic action</span>
          <span className="chip"><Zap size={26} strokeWidth={2.4} aria-hidden="true" /> Real time</span>
        </div>
      </>
    ),
  },

  /* 3 · Study of existing solutions */
  {
    id: 'existing', section: 'existing', title: 'Existing solutions and their limits',
    notes: 'Based on public product descriptions; these products evolve fast. Our gap: verifiable, private, multi-objective, advisory.',
    render: () => (
      <>
        <table className="table compact market">
          <thead><tr><th>Solution</th><th>Strength</th><th>Limit for our need</th></tr></thead>
          <tbody className="stagger">
            <tr><td><strong>GitHub Copilot</strong> (Actions)</td><td>Explains a failed job in plain language</td><td>Cloud LLM; its claims are not checked</td></tr>
            <tr><td><strong>GitLab Duo</strong> root cause</td><td>Root-cause suggestion inside GitLab CI</td><td>Tied to GitLab; cloud; paid tier</td></tr>
            <tr><td><strong>Datadog CI Visibility</strong></td><td>Pipeline monitoring, flaky tests</td><td>Dashboards; SaaS, data leaves the company</td></tr>
            <tr><td><strong>Snyk · Dependabot</strong></td><td>Dependency vulnerability alerts</td><td>Security only, no pipeline diagnosis</td></tr>
            <tr className="ours"><td><strong>IDP (ours)</strong></td><td>16 analyses · local models · guardrails</td><td>Prototype; small evaluation sample</td></tr>
          </tbody>
        </table>
        <p className="footnote">From public product descriptions (2026); features change quickly.</p>
      </>
    ),
  },

  /* 4 · Problem statement */
  {
    id: 'problem', section: 'problem', title: 'Problem statement', steps: 3,
    notes: 'Read the question slowly. The three criteria structure the rest of the talk.',
    render: ({ step }) => (
      <div className="problem">
        <blockquote className="big-quote">
          How can a team understand a failed CI/CD pipeline <span className="grad-text">in seconds</span>, with AI explanations
          that are <span className="grad-text">verifiable</span>, <span className="grad-text">private</span> and never act on their own?
        </blockquote>
        <div className="cols-3">
          <Reveal step={step} at={1} className="card spot pill-card"><Zap size={40} strokeWidth={2.4} aria-hidden="true" /><strong>Fast</strong><span>the decisive line and cause, not 2,000 log lines</span></Reveal>
          <Reveal step={step} at={2} className="card spot pill-card"><CheckCircle2 size={40} strokeWidth={2.4} aria-hidden="true" /><strong>Verifiable</strong><span>every claim backed by a computed fact</span></Reveal>
          <Reveal step={step} at={3} className="card spot pill-card"><Lock size={40} strokeWidth={2.4} aria-hidden="true" /><strong>Safe and private</strong><span>local models, no automatic action</span></Reveal>
        </div>
      </div>
    ),
  },

  /* 5 · Proposed solution */
  {
    id: 'solution', section: 'solution', title: 'Our solution: who does what?', steps: 3,
    notes: 'The key sentence of the project. This is our answer to the hallucination risk.',
    render: ({ step }) => (
      <div className="cols-3 roles">
        <Reveal step={step} at={1} className="card spot role">
          <IconTile icon={Cog} size={46} />
          <h3>Engines compute</h3>
          <p>Rules, statistics, graphs, classical models. Verifiable results.</p>
        </Reveal>
        <Reveal step={step} at={2} className="card spot role">
          <IconTile icon={MessageSquareText} size={46} />
          <h3>LLMs explain</h3>
          <p>Only from the computed facts. Every text is checked.</p>
        </Reveal>
        <Reveal step={step} at={3} className="card spot role">
          <IconTile icon={UserCheck} size={46} />
          <h3>Humans decide</h3>
          <p>No model authorizes, executes or deploys anything.</p>
        </Reveal>
      </div>
    ),
  },
  {
    id: 'agent', section: 'solution', title: 'The AI agent: a controlled loop', steps: 5,
    notes: 'Custom Python orchestrator (not LangGraph). Step through it, or click “Replay the loop”.',
    render: ({ step }) => <AgentLoop step={step} />,
  },

  /* 6 · Innovation & added value */
  {
    id: 'innovation', section: 'innovation', title: 'Innovation and added value',
    notes: 'Five differentiators. Insist on the guardrails that caught errors the external auditor missed.',
    render: () => (
      <div className="value-grid stagger">
        <div className="card spot value"><IconTile icon={BrainCircuit} /><h3>Hybrid AI</h3><p>Deterministic engines + LLM wording.</p></div>
        <div className="card spot value"><IconTile icon={ShieldCheck} /><h3>Guardrails</h3><p>Caught errors the Gemini audit missed.</p></div>
        <div className="card spot value"><IconTile icon={Lock} /><h3>Private by design</h3><p>Fine-tuned 4-bit models run locally.</p></div>
        <div className="card spot value"><IconTile icon={UserCheck} /><h3>Advisory agent</h3><p>Plans and explains; never acts.</p></div>
        <div className="card spot value"><IconTile icon={GitBranch} /><h3>Traceable</h3><p>Every answer cites its evidence.</p></div>
        <div className="card spot value accent-card"><IconTile icon={Sparkles} /><h3>One platform</h3><p>Dev, investigation, security, delivery.</p></div>
      </div>
    ),
  },
  {
    id: 'guardrails', section: 'innovation', title: 'Try our guardrails',
    notes: 'Click the examples. The “authorization” and “unit” cases are real errors found during our evaluation.',
    render: () => <GuardrailLab />,
  },

  /* 7 · BMC */
  {
    id: 'bmc', section: 'bmc', title: 'Business Model Canvas',
    notes: 'Click a block to enlarge it. These are business hypotheses to validate with pilot users.',
    render: () => (
      <>
        <BusinessCanvas />
        <p className="footnote">Business hypotheses, to validate with pilot users. Click a block to enlarge it.</p>
      </>
    ),
  },

  /* 8 · Covered SDGs */
  {
    id: 'sdg', section: 'sdg', title: 'Sustainable Development Goals we support', steps: 3,
    notes: 'Four UN SDGs, each with a concrete link to the product.',
    render: ({ step }) => <SdgCards step={step} />,
  },

  /* 9 · Chosen work methodology */
  {
    id: 'method', section: 'method', title: 'Work methodology: Design Thinking',
    notes: 'Walk through the 5 phases (click each). Stress the loop: test results (e.g. the guardrail errors found) fed the next prototype.',
    render: () => <DesignThinking />,
  },
  {
    id: 'data', section: 'method', title: 'Data we used', steps: 3,
    notes: 'Real data for evaluation, public data for training, simulation for security.',
    render: ({ step }) => (
      <div className="cols-3">
        <Reveal step={step} at={1} className="card spot">
          <IconTile icon={Github} />
          <h3>Real CI</h3>
          <p>Demo repository: 13 pipelines, 6 with deliberately injected failures.</p>
          <p className="muted">14 more real failure logs from 5 open-source projects.</p>
        </Reveal>
        <Reveal step={step} at={2} className="card spot">
          <IconTile icon={BookOpen} />
          <h3>Public datasets</h3>
          <p>Incidents (GitBugs), time series (NAB), IaC contracts.</p>
          <p className="muted">Used to fine-tune the Qwen3 profiles.</p>
        </Reveal>
        <Reveal step={step} at={3} className="card spot">
          <IconTile icon={FlaskConical} />
          <h3>Simulation</h3>
          <p>Local repository with Terraform and reference configurations.</p>
          <p className="muted">Only source for the security objective.</p>
        </Reveal>
      </div>
    ),
  },

  /* 10 · Global architecture */
  {
    id: 'architecture', section: 'architecture', title: 'Global architecture', steps: 6,
    notes: 'Reveal the arrows one by one. Click Gemini to talk about data masking.',
    render: ({ step }) => <ArchDiagram step={step} />,
  },
  {
    id: 'models', section: 'architecture', title: 'The AI layer: fine-tuned local models', steps: 4,
    notes: 'QLoRA in one sentence: small adapters trained on top of a 4-bit quantized model.',
    render: ({ step }) => (
      <>
        <ol className="pipeline-steps">
          {['Qwen3-4B-Instruct', 'QLoRA on Kaggle (T4 GPU)', 'Merge the adapters', 'GGUF Q4_K_M', 'Local Ollama'].map((s, i) => (
            <li key={s} className={`frag ${step >= Math.min(i, 4) ? 'on' : ''}`}><span className="step-num">{i + 1}</span>{s}</li>
          ))}
        </ol>
        <Reveal step={step} at={4}>
          <table className="table compact">
            <thead><tr><th>Objective</th><th>Profile</th><th>Data</th></tr></thead>
            <tbody>
              <tr><td>Developer</td><td>incident-retrieval-107</td><td>GitBugs v3</td></tr>
              <tr><td>Investigation</td><td>code-localization (base, no adapter)</td><td>—</td></tr>
              <tr><td>Security</td><td>iac-305</td><td>IaC contracts v2</td></tr>
              <tr><td>Delivery</td><td>anomaly-403</td><td>NAB v1</td></tr>
            </tbody>
          </table>
        </Reveal>
      </>
    ),
  },

  /* 11 · Final outputs */
  {
    id: 'outputs', section: 'outputs', title: 'Final outputs',
    notes: 'What we deliver. Then the evaluation on real pipelines.',
    render: () => (
      <div className="value-grid stagger">
        <div className="card spot value"><IconTile icon={MonitorSmartphone} /><h3>Web platform</h3><p>DevOps space, pipelines, Agent page, live updates.</p></div>
        <div className="card spot value"><IconTile icon={Boxes} /><h3>16 analyses</h3><p>4 objectives, each with its engine and stated limit.</p></div>
        <div className="card spot value"><IconTile icon={Bot} /><h3>AI agent</h3><p>Plans, explains, audited, guarded.</p></div>
        <div className="card spot value"><IconTile icon={BrainCircuit} /><h3>4 local AI profiles</h3><p>3 fine-tuned Qwen3 + 1 base model.</p></div>
        <div className="card spot value"><IconTile icon={TestTube2} /><h3>Tested</h3><p>381 unit tests, 284 end-to-end checks.</p></div>
        <div className="card spot value"><IconTile icon={BookOpen} /><h3>Report and code</h3><p>Git repository, README, technical report.</p></div>
      </div>
    ),
  },
  {
    id: 'results', section: 'outputs', title: 'Results on real pipelines',
    notes: 'Figures from the 1 November evaluation, after fixes. 13 pipelines is a small sample — say it.',
    render: () => (
      <>
        <div className="kpis stagger">
          <div className="kpi spot hero-kpi"><span className="big"><Counter to={6} /> / 6</span><span>real failures correctly named</span></div>
          <div className="kpi spot"><span className="big"><Counter to={13} /></span><span>GitHub pipelines evaluated</span></div>
          <div className="kpi spot"><span className="big">0.29 → 0.79</span><span>Hit@3 of the decisive log line</span></div>
          <div className="kpi spot"><span className="big"><Counter to={0} /></span><span>actions executed by AI</span></div>
        </div>
        <table className="table compact results">
          <thead><tr><th>Injected failure</th><th>Agent answer (translated from French)</th></tr></thead>
          <tbody className="stagger checks">
            <tr><td>add returns a − b</td><td><span className="ok">✓</span> “assertion error (−1 != 5)”</td></tr>
            <tr><td>requests==99.0.0</td><td><span className="ok">✓</span> “version not found”</td></tr>
            <tr><td>missing “:”</td><td><span className="ok">✓</span> “missing ':' … in calculator.py”</td></tr>
            <tr><td>numpy · division by zero · LICENSE</td><td><span className="ok">✓</span> cause named in all 3 cases</td></tr>
          </tbody>
        </table>
      </>
    ),
  },

  /* 12 · Marketing strategy */
  {
    id: 'marketing', section: 'marketing', title: 'Marketing strategy',
    notes: 'Positioning, offer, channels and assets (BMC, poster, commercial video). Pricing is a hypothesis.',
    render: () => (
      <div className="marketing">
        <div className="mk-left">
          <p className="positioning"><Megaphone size={36} strokeWidth={2.4} aria-hidden="true" /> <span>“{TALK.tagline}”</span></p>
          <div className="tiers stagger">
            <div className="tier card spot"><h3>Community</h3><p className="price">Free</p><p>1 repository · local models</p></div>
            <div className="tier card spot accent-card"><h3>Team</h3><p className="price">Per seat</p><p>Many repos · AI audit · support</p></div>
            <div className="tier card spot"><h3>Enterprise</h3><p className="price">Licence</p><p>On-premise · custom models</p></div>
          </div>
          <p className="channels"><strong>Channels</strong> GitHub Marketplace · website and live demo · DevOps meetups · LinkedIn · universities</p>
        </div>
        <div className="mk-right">
          <MediaSlot kind="image" src={TALK.poster} label="Poster" hint="Add public/poster.png and set poster in config.js" />
          <MediaSlot kind="video" src={TALK.promoVideo} label="Commercial video" hint="Add public/promo.mp4 and set promoVideo in config.js" />
        </div>
      </div>
    ),
  },

  /* 13 · Demonstration video */
  {
    id: 'demo', section: 'demo', title: 'Demonstration',
    notes: 'Play the video. If it fails, switch to the live portal: http://127.0.0.1:8010/ · Repository filter idp-demo-calculator.',
    render: () => (
      <div className="demo-layout">
        <MediaSlot kind="video" src={TALK.demoVideo} label="Demonstration video" hint="Add public/demo.mp4 and set demoVideo in config.js" />
        <ol className="demo-steps compact-steps stagger">
          <li className="spot"><span className="step-num">1</span><span>DevOps space · 13 pipelines</span></li>
          <li className="spot"><span className="step-num">2</span><span>Syntax failure · decisive line</span></li>
          <li className="spot"><span className="step-num">3</span><span>Agent reasoning · guardrails</span></li>
          <li className="spot"><span className="step-num">4</span><span>Security · public SSH found</span></li>
        </ol>
      </div>
    ),
  },

  /* 14 · Conclusion and future perspectives */
  {
    id: 'end', section: 'conclusion', title: 'Conclusion and future perspectives', layout: 'end',
    notes: 'Achievements, honest limits, next steps. Then thank the jury and open the questions (10 min).',
    render: () => (
      <div className="end-slide">
        <p className="motto"><span className="grad-text">Engines compute · LLMs explain · humans decide.</span></p>
        <div className="cols-3 stagger">
          <div className="card spot ok-card"><h3 className="with-icon"><CheckCircle2 size={36} strokeWidth={2.4} className="ok" aria-hidden="true" /> Achieved</h3>
            <ul><li>6/6 real causes named</li><li>Errors blocked by guardrails</li><li>Zero AI action</li></ul></div>
          <div className="card spot bad-card"><h3 className="with-icon"><XCircle size={36} strokeWidth={2.4} className="bad" aria-hidden="true" /> Limits</h3>
            <ul><li>Small evaluation sample</li><li>Prediction below baseline</li><li>4 GB GPU is slow</li></ul></div>
          <div className="card spot"><h3 className="with-icon"><Rocket size={36} strokeWidth={2.4} className="ok" aria-hidden="true" /> Next</h3>
            <ul><li>Pilot with real teams</li><li>Security on real repos</li><li>Faster GPU, SaaS beta</li></ul></div>
        </div>
        <p className="thanks"><Activity size={30} strokeWidth={2.4} aria-hidden="true" /> Thank you — questions welcome. <span className="muted small">Generative AI tools used during development are declared in the report.</span></p>
      </div>
    ),
  },
];
