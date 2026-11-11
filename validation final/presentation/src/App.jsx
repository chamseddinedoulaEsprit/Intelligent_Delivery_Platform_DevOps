import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { flushSync } from 'react-dom';
import { Maximize2, Minimize2 } from 'lucide-react';
import { SECTIONS, slides } from './slides.jsx';
import { NetworkBackground } from './components.jsx';
import { TALK } from './config.js';

// Fixed 16:9 stage scaled to the screen: identical layout on any projector resolution.
const STAGE_W = 1600;
const STAGE_H = 900;
const TALK_SECONDS = TALK.minutes * 60;

function readHash() {
  const n = parseInt(window.location.hash.replace('#/', ''), 10);
  return Number.isFinite(n) ? Math.min(Math.max(n - 1, 0), slides.length - 1) : 0;
}

function readTheme() {
  try { return localStorage.getItem('idp-theme') || 'light'; } catch { return 'light'; }
}

function useStageScale() {
  const [scale, setScale] = useState(1);
  useLayoutEffect(() => {
    const fit = () => setScale(Math.min(window.innerWidth / STAGE_W, window.innerHeight / STAGE_H));
    fit();
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, []);
  return scale;
}

function formatTime(seconds) {
  const s = Math.max(0, Math.round(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

const canAnimate = () => !window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* Full screen of the whole deck (with the older WebKit prefix as a fallback). */
const fullscreenElement = () => document.fullscreenElement || document.webkitFullscreenElement;
function toggleFullscreen() {
  if (fullscreenElement()) (document.exitFullscreen || document.webkitExitFullscreen)?.call(document);
  else {
    const root = document.documentElement;
    (root.requestFullscreen || root.webkitRequestFullscreen)?.call(root)?.catch?.(() => {});
  }
}

function useIsFullscreen() {
  const [full, setFull] = useState(() => !!fullscreenElement());
  useEffect(() => {
    const sync = () => setFull(!!fullscreenElement());
    document.addEventListener('fullscreenchange', sync);
    document.addEventListener('webkitfullscreenchange', sync);
    return () => {
      document.removeEventListener('fullscreenchange', sync);
      document.removeEventListener('webkitfullscreenchange', sync);
    };
  }, []);
  return full;
}

/* Mouse-following highlight on cards (".spot"): sets --mx/--my in the element's own (unscaled) pixels. */
function useSpotlight() {
  useEffect(() => {
    const move = (e) => {
      const el = e.target.closest?.('.spot');
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const ratio = el.offsetWidth / rect.width;
      el.style.setProperty('--mx', `${(e.clientX - rect.left) * ratio}px`);
      el.style.setProperty('--my', `${(e.clientY - rect.top) * ratio}px`);
      // 3D tilt toward the pointer (at most 5 degrees), used by .tilt:hover
      el.style.setProperty('--rx', `${(0.5 - (e.clientY - rect.top) / rect.height) * 5}deg`);
      el.style.setProperty('--ry', `${((e.clientX - rect.left) / rect.width - 0.5) * 5}deg`);
    };
    document.addEventListener('pointermove', move);
    return () => document.removeEventListener('pointermove', move);
  }, []);
}

export default function App() {
  const scale = useStageScale();
  useSpotlight();
  const stageRef = useRef(null);
  const [index, setIndex] = useState(readHash);
  const [step, setStep] = useState(0);
  const [direction, setDirection] = useState('fwd');
  const [overview, setOverview] = useState(false);
  const [help, setHelp] = useState(false);
  const [notes, setNotes] = useState(false);
  const [theme, setTheme] = useState(readTheme);
  const [elapsed, setElapsed] = useState(0);
  const [running, setRunning] = useState(false);
  const [laser, setLaser] = useState(null);       // null = off, else {x, y} in stage pixels
  const isFull = useIsFullscreen();
  const [hint, setHint] = useState(true);
  const [splash, setSplash] = useState(null);     // chapter screen shown when a new section starts
  const started = useRef(false);

  const slide = slides[index];
  const lastStep = slide.steps || 0;

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('idp-theme', theme); } catch { /* private mode: theme is not remembered */ }
  }, [theme]);

  useEffect(() => { window.history.replaceState(null, '', `#/${index + 1}`); }, [index]);
  useEffect(() => { const id = setTimeout(() => setHint(false), 6000); return () => clearTimeout(id); }, []);

  useEffect(() => {
    if (!running) return undefined;
    const id = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(id);
  }, [running]);

  useEffect(() => {
    if (!splash) return undefined;
    const id = setTimeout(() => setSplash(null), 1100);
    return () => clearTimeout(id);
  }, [splash]);

  const goTo = useCallback((i, atEnd = false) => {
    const target = Math.min(Math.max(i, 0), slides.length - 1);
    if (target === index) { setOverview(false); return; }
    const dir = target < index ? 'back' : 'fwd';
    const section = slides[target].section;
    const newChapter = dir === 'fwd' && section && section !== slides[index].section && canAnimate();
    const apply = () => {
      setDirection(dir);
      setIndex(target);
      setStep(atEnd ? slides[target].steps || 0 : 0);
      setOverview(false);
      if (newChapter) {
        const n = SECTIONS.findIndex((s) => s.id === section);
        setSplash({ n: n + 1, label: SECTIONS[n].label, key: Date.now() });
      }
    };
    // New chapter: the chapter screen covers the switch. Otherwise the View Transitions API slides the old slide
    // out while the new one arrives (Chrome/Edge); plain switch where unsupported.
    document.documentElement.dataset.dir = dir;
    if (!newChapter && document.startViewTransition && canAnimate()) document.startViewTransition(() => flushSync(apply));
    else apply();
  }, [index]);

  const next = useCallback(() => {
    if (!started.current) { started.current = true; setRunning(true); }   // the timer starts with the talk
    setHint(false);
    if (step < lastStep) setStep(step + 1);
    else if (index < slides.length - 1) goTo(index + 1);
  }, [step, lastStep, index, goTo]);

  const prev = useCallback(() => {
    if (step > 0) setStep(step - 1);
    else if (index > 0) goTo(index - 1, true);
  }, [step, index, goTo]);

  useEffect(() => {
    const onKey = (e) => {
      const tag = e.target.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') { if (e.key === 'Escape') e.target.blur(); return; }
      // A focused video keeps Space (play/pause) and arrows (seek); Escape gives the keys back to the deck.
      if (tag === 'VIDEO') { if (e.key === 'Escape') e.target.blur(); return; }
      const onButton = tag === 'BUTTON';
      const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
      if (['ArrowRight', 'PageDown'].includes(key) || ((key === ' ' || key === 'Enter') && !onButton)) { e.preventDefault(); next(); }
      else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(key)) { e.preventDefault(); prev(); }
      else if (key === 'Home') goTo(0);
      else if (key === 'End') goTo(slides.length - 1);
      else if (key === 'o') setOverview((v) => !v);
      else if (key === 'n') setNotes((v) => !v);
      else if (key === 't') setTheme((t) => (t === 'light' ? 'dark' : 'light'));
      else if (key === 'l') setLaser((v) => (v ? null : { x: -100, y: -100 }));
      else if (key === 'c') { started.current = true; setRunning((r) => !r); }
      else if (key === 'r') setElapsed(0);
      else if (key === '?' || key === 'h') setHelp((v) => !v);
      else if (key === 'f') toggleFullscreen();
      else if (key === 'Escape') { setOverview(false); setHelp(false); setLaser(null); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [next, prev, goTo]);

  const moveLaser = (e) => {
    if (!laser || !stageRef.current) return;
    const rect = stageRef.current.getBoundingClientRect();
    setLaser({ x: (e.clientX - rect.left) / scale, y: (e.clientY - rect.top) / scale });
  };

  const remaining = TALK_SECONDS - elapsed;
  const SlideBody = slide.render;
  const currentSection = SECTIONS.findIndex((s) => s.id === slide.section);

  return (
    <div className={`viewport ${laser ? 'laser-on' : ''}`} onPointerMove={moveLaser}>
      <div ref={stageRef} className="stage" style={{ width: STAGE_W, height: STAGE_H, transform: `translate(-50%, -50%) scale(${scale})` }}>
        <div className="bg" aria-hidden="true"><span className="blob b1" /><span className="blob b2" /><span className="blob b3" /><NetworkBackground /></div>

        {slide.section && (
          <nav className="chapters" aria-label="Chapters">
            {SECTIONS.map((s, i) => (
              <button key={s.id} type="button" onClick={() => goTo(slides.findIndex((x) => x.section === s.id))}
                      className={i === currentSection ? 'current' : i < currentSection ? 'past' : ''}
                      aria-current={i === currentSection ? 'step' : undefined} title={s.label} aria-label={`${i + 1}. ${s.label}`}>
                <span className="ch-num">{String(i + 1).padStart(2, '0')}</span>
                {i === currentSection && <span className="ch-label">{s.label}</span>}
              </button>
            ))}
          </nav>
        )}

        <main className={`slide slide-${slide.layout || 'default'} ${document.startViewTransition ? '' : `enter-${direction}`}`} key={slide.id}
              aria-roledescription="slide" aria-label={`${index + 1} of ${slides.length}: ${slide.title}`}>
          {slide.layout !== 'title' && slide.heading !== false && <h2>{slide.title}</h2>}
          <SlideBody step={step} goTo={goTo} fullscreen={{ active: isFull, toggle: toggleFullscreen }} />
        </main>

        <footer className="deck-footer">
          <div className="progress" aria-hidden="true"><span style={{ width: `${((index + 1) / slides.length) * 100}%` }} /></div>
          <span className="footer-title"><span className="logo" aria-hidden="true">◆</span>{TALK.title}</span>
          <span className={`timer ${remaining <= 120 ? 'warn' : ''} ${running ? '' : 'paused'}`} title="C: start / pause · R: reset">
            {remaining <= 120 ? '⏱ ' : ''}{formatTime(remaining)}{running ? '' : ' ⏸'}
          </span>
          <span className="counter">{index + 1} / {slides.length}</span>
          <button type="button" className={`fs-button ${isFull ? 'on' : ''}`} onClick={toggleFullscreen}
                  aria-pressed={isFull} title="F: full screen">
            {isFull ? <Minimize2 size={24} strokeWidth={2.4} aria-hidden="true" /> : <Maximize2 size={24} strokeWidth={2.4} aria-hidden="true" />}
            <span>{isFull ? 'Exit full screen' : 'Full screen'}</span>
          </button>
          <nav className="footer-nav" aria-label="Navigation">
            <button type="button" onClick={prev} aria-label="Previous">←</button>
            <button type="button" onClick={() => setOverview(true)} aria-label="Overview">▦</button>
            <button type="button" onClick={next} aria-label="Next">→</button>
          </nav>
        </footer>

        {splash && (
          <div className="splash" key={splash.key} aria-hidden="true">
            <span className="splash-num">{String(splash.n).padStart(2, '0')}</span>
            <span className="splash-label">{splash.label}</span>
          </div>
        )}

        {hint && index === 0 && <div className="hint-toast" role="status">→ next · ← previous · F full screen · ? help</div>}

        {notes && slide.notes && (
          <aside className="notes" aria-label="Speaker notes"><strong>Notes</strong> · {slide.notes}</aside>
        )}

        {laser && <span className="laser" style={{ left: laser.x, top: laser.y }} aria-hidden="true" />}

        {overview && (
          <div className="overlay" role="dialog" aria-label="Slide overview">
            <h2>Overview</h2>
            <ol className="overview-grid">
              {slides.map((s, i) => (
                <li key={s.id}>
                  <button type="button" className={`spot ${i === index ? 'current' : ''}`} onClick={() => goTo(i)}>
                    <span className="num">{i + 1}</span>
                    <span><small>{SECTIONS.find((x) => x.id === s.section)?.label || 'Opening'}</small>{s.title}</span>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        )}

        {help && (
          <div className="overlay help" role="dialog" aria-label="Keyboard shortcuts">
            <h2>Shortcuts</h2>
            <dl>
              <dt>→ · Space · Enter</dt><dd>next (step, then slide)</dd>
              <dt>←</dt><dd>previous</dd>
              <dt>F</dt><dd>full screen</dd>
              <dt>L</dt><dd>laser pointer</dd>
              <dt>O</dt><dd>overview</dd>
              <dt>T</dt><dd>light / dark theme</dd>
              <dt>N</dt><dd>speaker notes</dd>
              <dt>C · R</dt><dd>timer: pause · reset</dd>
              <dt>Esc</dt><dd>close</dd>
            </dl>
          </div>
        )}
      </div>
    </div>
  );
}
