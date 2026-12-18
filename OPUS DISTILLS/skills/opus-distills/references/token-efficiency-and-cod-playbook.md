# Token-Efficiency, Prompt Caching & Chain-of-Draft (CoD) Playbook (`opus-distills`)

Distilled from **Anthropic Official Prompt Caching & Skill Best Practices**, **Chain-of-Draft (arXiv:2502.18600)**, and **JetBrains / SWE-Agent Observation Masking (arXiv:2508.21433)**.

---

## 1. Forensic Audit of Why Agents Burn Tokens (And What Actually Fixes It)

| Bottleneck | Naive Fix (What Destroys Quality) | Opus 5.5 Distilled Fix (70–85% Savings, 100% Quality) |
|---|---|---|
| **1. System & Skill Prompt Bloat** | Deleting critical design/security rules or running lossy compression on rules (causes agent to forget `#6366f1` bans, `useGSAP` cleanup, or SSR guards). | **3-Tier Progressive Disclosure:**<br>• **Tier 1 (Frontmatter):** `~40 tokens` per skill.<br>• **Tier 2 (`SKILL.md`):** Dense Markdown tables (`~800–1,200 tokens`) containing 100% of hard constraints.<br>• **Tier 3 (`references/`):** Heavy code templates & case studies loaded *only* when executing that exact sub-task. |
| **2. Prompt Cache Invalidations** | Putting dynamic timestamps/state at the top of the system prompt OR dynamically mutating the top-level `tools` JSON array on every turn. | **Strict Prefix Order (`tools -> system -> messages`):**<br>Keep `tools` and `system` 100% static so Anthropic/OpenAI/Gemini Prompt Caching hits a **90% input token discount** on every turn. Load skills dynamically (`skill` / `read`) or append state at the tail of `messages`. |
| **3. Verbose Chain-of-Thought (CoT)** | Writing 600-word essay monologues before every tool call (*"First I should consider how the user might want the button..."*). | **Chain-of-Draft (CoD) (`arXiv:2502.18600`):**<br>Enforce `<= 6 words` per reasoning step:<br>`[Hero lacks focal] -> [Cause: 5 accents] -> [Fix: 2 max]`.<br>Matches 100% reasoning accuracy with **76% fewer output tokens**. |
| **4. Observation & Terminal Bloat** | Running `cat` on 1,000-line files or dumping raw `npm run build` / DOM HTML into the chat history (re-sent on every subsequent turn!). | **Source-Level Observation Masking (`arXiv:2508.21433`):**<br>• Read files with bounded `offset`/`limit` (`<= 120 lines` when slicing large files).<br>• Filter shell outputs: `npm run build 2>&1 \| tail -n 25`, `grep -n "pattern" file`.<br>• Never print raw base64 or minified bundles to stdout. |
| **5. Multi-Turn Chat History Snowball** | Sending 25 turns of back-and-forth debugging history on every new prompt. | **On-Disk State Checkpointing (`readme-ai-agent/AGENTS.md`):**<br>Keep `readme-ai-agent/AGENTS.md` updated as a `< 150-token` state snapshot (`Current Phase`, `Locked Tokens`, `Last Git Tag`, `Next Step`). After `/clear` or compaction, reading `readme-ai-agent/AGENTS.md` + `TASK.md` restores 100% context in `< 300 tokens`! |

---

## 2. Chain-of-Draft (CoD) vs Verbose CoT — Concrete Comparison

### ❌ BAD (Verbose CoT — 145 Tokens, Slow, Zero Extra Accuracy)
> *"Okay, the user wants me to fix the laggy animation on their React landing page and make the hero look better. Let me think about why React animations lag. Usually, when people use GSAP in React, they might be using `useEffect` without cleaning up, or maybe they are animating `width` and `height` or `top` and `left` which triggers browser layout recalculations on every frame. Also for the mouse follower, they might be calling `gsap.to` inside `onMouseMove`. Let me check the component and replace those with `useGSAP`, `x`/`y` transforms, and `gsap.quickTo`..."*

### ✅ GOOD (Opus 5.5 Chain-of-Draft — 28 Tokens, 81% Saved, 100% Precision)
```text
[CoD]
1. Lag cause: `top/left` layout thrash + raw `gsap.to` in `mousemove`.
2. Fix: `useGSAP(scope)` + `x/y/autoAlpha` + `gsap.quickTo()`.
3. Hero fix: Apply OpenDesign 8-Dim (cap `--accent` to 2/vp, H1 `4.2x` scale).
```

---

## 3. Seamless Inter-Skill Continuity Map (How All Skills Connect Without Redundancy)

Every skill reads and writes to a specific slice of `readme-ai-agent/` so no two skills repeat work or re-ask the same questions:

```text
[User Prompt]
     │
     ▼
┌──────────────────────────────────────────────────────────┐
│  /opus-distills  OR  /web-master-agent (Triage Router)│
│  Reads: AGENTS.md + readme-ai-agent/AGENTS.md (<150 tok)  │
└────┬───────────────┬────────────────┬───────────────┬────┘
     │ (Phase 0)     │ (Phase 1)      │ (Phase 2)     │ (Phase 3)
     ▼               ▼                ▼               ▼
┌──────────┐   ┌────────────┐   ┌───────────┐   ┌──────────────┐
│brainstorm│   │web-planning│   │web-design │   │web-debugging │
│3-5 Angles│──▶│PRD.md      │──▶│STYLE-GUIDE│──▶│SECURITY.md   │
│Psych+Case│   │SEO-GEO.md  │   │8-Dim + DNA│   │DESIGN-CRITIQ │
└──────────┘   │TASK.md     │   └─────┬─────┘   │BUG-AND-FIX.md│
               └────────────┘         │         └──────┬───────┘
                                      ▼                │
                                ┌───────────┐          │
                                │web-animat.│          ▼
                                │GSAP/Scroll│   ┌──────────────┐
                                │web-builder│──▶│web-optimizat.│
                                │RestoreTag │   │TECHSTACK.md  │
                                └───────────┘   └──────────────┘
```

---

## 4. Native Code-First Audit & Anti-Plenger Rule (Zero External Hook Bloat)

### A. "Think in Code, Not in Context" (1 Script Replaces 47 File Reads)
When you need to audit a codebase across 20+ files (e.g., find all components missing `export const dynamic = 'force-static'`, check image sizes, extract hex colors, or check heading hierarchy), **DO NOT read 30 files sequentially into context (`700 KB`)**.
Run one short stdlib script via `shell` / `run_command` that computes the answer and prints **only the compact summary (`< 3 KB`)**:

```bash
# ❌ BAD: Reading 25 page.tsx files one by one (burns 60,000+ tokens)
# ✅ GOOD (Think in Code — 1 call, < 500 tokens returned!):
python3 -c '
import glob, re
for p in sorted(glob.glob("src/app/**/page.tsx", recursive=True)):
    txt = open(p).read()
    has_static = "force-static" in txt
    h1_count = len(re.findall(r"<h1[\s>]", txt))
    print(f"{p}: force-static={has_static}, h1_count={h1_count}")
'
```

### B. Anti-Plenger Full-Read Rule & Split-Channel Law
1. **Never Block Native File Reads:** Do NOT install aggressive `PreToolUse` interception hooks that block `read` / `read_file` or replace file reads with blind keyword snippets.
2. **100% Full Read on Active Code Files:** Whenever editing a `.tsx`, `.ts`, `.css`, `.py`, or config file (`< 400 lines`), read the file directly so you have 100% structural awareness.
3. **Filter ONLY Noisy Logs & Bulk Scans:** Use `tail -n 25`, `grep`, or summary scripts strictly for build outputs, test logs, or counting across 50+ files.
4. **Split-Channel Separation:**
   - Keep raw tool noise out of context.
   - Keep internal CoD reasoning `<= 6 words/step`.
   - Keep chat replies ultra-terse (`Indo-Caveman Ultra`).
   - Keep code, UI, & deliverable files **100% uncut** on disk (`0%` truncation).

---

## 5. `Indo-Caveman Ultra` + `Ponytail YAGNI Ultra` Distillation (`JuliusBrussee/caveman`, `caveman-micro`, `DietrichGebert/ponytail`, `JayPokale/Chisle`)

| Framework | Core Mechanism | Verified Benchmark |
|---|---|---|
| **`JuliusBrussee/caveman` (`ultracave`)** | Strip pleasantries, intros, outros, articles, and filler; keep code, paths, commands, negations, and numbers verbatim. | **-65% prose output tokens**, **1.4–2.4x cheaper** (Adobe Research & JetBrains). |
| **`kuba-guzik/caveman-micro`** | 6-line micro permission prompt (`85 tokens`) instead of verbose 552-token tutorials. | **-21% output tokens on Claude Opus** (`100%` quality, zero missing facts). |
| **`DietrichGebert/ponytail` + `JayPokale/Chisle`** | **YAGNI Decision Ladder** (`Skip speculative -> Reuse repo -> Stdlib/Native -> Installed deps -> Minimal surgical patch`) + tool-output compression. | **-29% billed output tokens**, **45% shorter answers**, **156/156 accuracy**. |

### Critical Co-Founder Guardrails (Preventing the 3 Failure Modes of Raw "Ultra")
1. **No Cryptic Abbreviations That Cause Follow-Up Turns:** Never invent unreadable shorthand (`cfg`, `impl`, mangled broken grammar) that forces the user to ask a follow-up question (1 extra turn re-sends 20,000+ input tokens!). Use crisp, natural Indonesian fragments (`[Status/Hasil] -> [Akar Masalah] -> [Fix] -> [Next?]`).
2. **No Code-Golf on Production Files:** Apply YAGNI to *architectural scope and diff size* (no unrequested wrappers, no reprinting unchanged files in chat), NEVER by stripping trust-boundary validation, error handling, or writing unreadable one-liners on disk.
3. **Never Use Caveman Voice on Client-Facing Deliverables:** Website copywriting, Instagram captions (`@djadi.creative`), WhatsApp customer chats (Tiar Property / Djadi Creative), and PDF slide decks must always use persuasive, natural human language.
