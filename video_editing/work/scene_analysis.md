# Scene analysis: `validation final/demo.mp4`

Analysis performed without modifying the source.
- SHA-256 of the source: `work/source_sha256.txt`.
- Read-only tools: `scripts/mp4_probe.py`, `scripts/extract_frames_chrome.py`, `scripts/analyze_frames.py`.

## 1. Technical characteristics

| Property | Value |
|---|---|
| Duration | 687.4 s (11 min 27 s) |
| Video | H.264 (`avc1`), **1918 × 946**, **30 fps constant**, 20,623 frames, 128 keyframes |
| Audio | AAC (`mp4a`), stereo, 48 kHz |
| Audio content | Faint ambient noise and clicks: median RMS −43.5 dBFS, max −31.7 dBFS, no segment above −40 dBFS lasting more than 8 s. **No narration to keep.** It will be removed. |
| Static stretches (no change ≥ 6 s) | 26 stretches, **252 s in total**: waits, reading, scrolling pauses |
| Interface language | French (application UI and GitHub in French/English) |

**Consequence for 1920 × 1080:** the source is 946 px high. To avoid distortion and needless upscaling, the interface will be **framed at 1:1 or slightly reduced inside a branded 1920 × 1080 canvas**. Zooms stay moderate (≤ 1.5×).

## 2. What the product actually is

IDP is a **CI/CD pipeline diagnosis platform** for software delivery. It is not a logistics platform: the video shows **no** orders, parcel deliveries, vehicle tracking or logistics operations. What it really demonstrates:

1. A **DevOps dashboard** "Du commit à la décision": 4 business objectives (BO1–BO4), pipeline health ring (30 %, then 54 % filtered on `idp-demo-calculator`), pipeline cards.
2. **Real GitHub Actions runs** of the `idp-demo-calculator` repository: failed and fixed runs (package, exception, module, syntax, dependency, failing test).
3. Real **commit diffs** that introduced each failure.
4. **Pipeline page** in the portal: failed job, **decisive log line**, **AI agent answer** and the "advisory only" notice.
5. **Workflow steps graph** (lint → test → package) with the **critical path** highlighted.
6. **Objective rings** (BO1 4/4, BO2 4/4, BO3 3/4, BO4 3/4) and **analysis results** with "View the result and its evidence".
7. Several failure types analysed: missing file in the package (5aa491f), syntax error (436888a), unknown dependency version `requests==99.0.0`, failing test (21b34be `add`), missing module.
8. **Traceable evidence** (`WORKFLOW_DEFINITION` evidence page).

## 3. Scene log

Importance: ★★★ key moment · ★★ useful · ★ secondary. "Excluded" = never used.

| # | Start–End | Description | Imp. | Visual quality | Technique | Proposed title | Decision |
|---|---|---|---|---|---|---|---|
| S01 | 00:00–00:10 | GitHub Actions: run list of `idp-demo-calculator` | ★★ | Good, dark UI | Slow push-in | — | Alternative to S06 |
| **S02** | **00:11–00:39** | **VS Code with `auth.json` and readable backend tokens (operator + viewer)** | — | — | — | — | **⛔ EXCLUDED: secret visible** |
| S03 | 00:40–00:58 | Portal dashboard "Du commit à la décision": 4 objectives, health ring 30 %, cards | ★★★ | Good | Ken Burns towards the ring | "Every pipeline at a glance" | **Kept** (≈ 9 s) |
| S04 | 01:00–01:08 | Dashboard filtered on `idp-demo-calculator` (54 %) | ★★ | Good | Cross-dissolve | — | Kept as closing backdrop |
| S05 | 01:10–01:58 | GitHub Actions: list of real runs (red/green), long scrolling | ★★ | Good, but long | Keep 4 s, zoom on red runs | "Real failures from GitHub Actions" | **Kept** (≈ 4 s) |
| S06 | 02:00–02:06 | GitHub run graph lint → test → package, package failed | ★★★ | Good | Zoom on the red node | (same section) | **Kept** (≈ 4 s) |
| S07 | 02:10–02:14 | Back to the dashboard | ★ | — | — | — | Removed (redundant) |
| S08 | 02:15–02:28 | Portal pipeline page (5aa491f): failed job, decisive log line, **agent answer** | ★★★ | Good, dense text | Push-in on the answer, highlight frame | "The AI agent explains the failure" | **Kept** (≈ 10 s) |
| S09 | 02:30–02:38 | GitHub repository README | ★ | — | — | — | Removed |
| S10 | 02:40–03:02 | Commit 5aa491f diff (archive includes `LICENSE`) | ★★ | Good, small code | Zoom on the changed line | "Real failures…" (overlay) | **Kept** (≈ 3 s) |
| S11 | 03:08–03:16 | Same pipeline page (repeat of S08) | ★ | — | — | — | Removed (duplicate) |
| S12 | 03:18–03:26 | **Workflow steps graph + critical path** | ★★★ | Good | Slow pan left→right | "Critical path, computed — not guessed" | **Kept** (≈ 6 s) |
| S13 | 03:28–03:36 | **Objective rings BO1–BO4** | ★★★ | Good | Push-in | "16 analyses · 4 business objectives" | **Kept** (≈ 4 s) |
| S14 | 03:40–04:28 | Analysis results (decisive line, CI/CD behaviour, critical path) with expanded explanations | ★★★ | Good but long, lots of scrolling | Keep 2 short excerpts with zoom | "Every result comes with its evidence" | **Kept** (≈ 9 s) |
| S15 | 04:30–04:32 | Pipeline page (repeat) | ★ | — | — | — | Removed |
| **S16** | **04:33–04:41** | **Google AI Studio (API keys page)**, no key visible but external to the product | — | — | — | — | **⛔ EXCLUDED: external service, credentials page** |
| S17 | 04:42–05:08 | Dashboard / grid of calculator pipelines / back to GitHub | ★ | Scrolling | — | — | Removed |
| S18 | 05:10–05:28 | Pipeline "module missing" (numpy): agent answer | ★★ | Good | Short excerpt | (montage "Every kind of failure") | Optional (reserve) |
| S19 | 05:30–06:38 | Results again, grids, commit list | ★ | Repetitive | — | — | Removed |
| S20 | 06:40–06:48 | GitHub run "syntax-broken": lint failed | ★★ | Good | Fast cut | "Syntax error" | **Kept** (≈ 2 s) |
| S21 | 06:50–07:05 | Portal: agent answer about the missing `:` | ★★★ | Good | Push-in on the answer | "Syntax error" | **Kept** (≈ 5 s) |
| S22 | 07:10–07:16 | Commit 436888a diff (`def multiply(a, b)` without `:`) | ★★ | Good | Zoom on the line | "Syntax error" | **Kept** (≈ 2 s) |
| S23 | 07:20–07:36 | GitHub run graph again, grid of pipelines | ★ | Repetitive | — | — | Removed |
| S24 | 07:38–07:48 | Pipeline "deps-broken": hypothesis + `requests==99.0.0` | ★★★ | Good | Push-in | "Unknown dependency version" | **Kept** (≈ 5 s) |
| S25 | 07:50–08:38 | Commit list, diff 22e434b, GitHub run, workflow steps, objectives | ★ | Repetitive | — | — | Removed (already shown) |
| S26 | 08:40–08:48 | Pipeline 21b34be: failing test, agent answer `-1 != 5` | ★★★ | Good | Push-in | "Failing test" | **Kept** (≈ 5 s) |
| S27 | 08:50–09:48 | Commit list, diff 21b34be, GitHub run, repeats of the pipeline page | ★ | Repetitive | — | — | Removed |
| S28 | 09:50–09:58 | **`WORKFLOW_DEFINITION` evidence page** (provenance, source excerpt) | ★★ | Good, small text | Slow push-in | "Traceable evidence" | **Kept** (≈ 4 s) |
| S29 | 10:00–10:48 | Results and explanations again | ★ | Repetitive | — | — | Removed |
| S30 | 10:50–11:27 | Calculator dashboard, scrolling back up to "Du commit à la décision" | ★★ | Good | Slow pull-out, transition to the end card | — | **Kept** (≈ 6 s, closing) |

## 4. Strongest moments
1. **S08 / S21 / S24 / S26**: the agent answer that **names the real cause** (missing file, syntax, dependency, failing test).
2. **S12**: workflow graph with the critical path.
3. **S13**: four business objectives at a glance.
4. **S03**: dashboard and health ring.
5. **S06 + S10 / S22**: the proof that the failures come from **real GitHub runs and real commits**.

## 5. What must never appear
- **00:11–00:39**: `auth.json` with readable tokens (operator and viewer).
- **04:33–04:41**: Google AI Studio page.
- No statistics other than those visible on screen. In particular, no "6/6" and no percentage that the video doesn't show (the 30 % and 54 % rings are visible, so they can be shown).
