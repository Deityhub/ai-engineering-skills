# AI Engineering Skills — Complete Software Development Company

> **A curated collection of production-grade skills that work together as an agentic software development company.** Each skill represents a specialized role; together they form a complete lifecycle from vision to running software.

---

## 🏢 The Company Org Chart

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AI ENGINEERING COMPANY                              │
│              (root orchestrator: lifecycle state machine + gates)           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────┐ │
│   │   PRODUCT    │───▶│   DESIGN     │───▶│  STAFF ENG   │───▶│ PLATFORM │ │
│   │ ENGINEERING  │    │   (UI/UX)    │    │  (CODE)      │    │  (INFRA) │ │
│   └──────────────┘    └──────────────┘    └──────────────┘    └──────────┘ │
│                                                                             │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────────────────────┐ │
│   │   SECURITY   │    │     AI       │    │    REVIEW & VALIDATION       │ │
│   │ ENGINEERING  │    │ ENGINEERING  │    │  (QA + independent verdicts) │ │
│   └──────────────┘    └──────────────┘    └──────────────────────────────┘ │
│                                                                             │
│        intake → plan → build → verify → review → release → measure          │
│        (evidence ledger • four human gates • capability registry)           │
└─────────────────────────────────────────────────────────────────────────────┘
```

The collection also includes **review-validation** (quality ownership and independent
verification), **ai-engineering** and **security-engineering** (specialist engineering
roles), plus **skill-author**, which documents the house structure for new skills and is
repo-internal rather than part of the delivery catalog.

---

## 🎯 The Agentic Development Loop

```
┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐
│ INTAKE  │─▶│  PLAN   │─▶│  BUILD  │─▶│ VERIFY  │─▶│ REVIEW  │─▶│ RELEASE │
│ baseline│  │ + gate  │  │         │  │  (QA)   │  │ + gate  │  │ + gate  │
└─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └────┬────┘
      conditional phases (ui / security / ai / data) insert after PLAN  │
                                                                        ▼
                     ┌─────────────────────────────────────────────────────┐
                     │  POST-RELEASE → outcome verified (close gate)       │
                     │  metrics • feedback • flag cleanup • adopt/iterate/ │
                     │  rollback/retire decision                           │
                     └─────────────────────────────────────────────────────┘
       driven by ai-engineering-company/scripts/lifecycle.py:
       evidence ledger • four human gates • registry-driven skill routing
       concurrent independent phases (runnable fan-out, locked state)
```

---

## 📦 Skills Catalog

| Skill | Role | Trigger | Core Output |
|-------|------|---------|-------------|
| **[ai-engineering-company](./ai-engineering-company/)** | **Engineering Company (root)** | End-to-end software delivery | Lifecycle state machine, routing, evidence ledger, gates |
| **[product-engineering](./product-engineering/)** | **Product Lead** | Strategy, PRDs, prioritization, experiments, metrics, docs, post-launch | Plans/PRDs, docs updates, outcome reviews |
| **[design-skill](./design-skill/)** | **Senior Designer** | UI components, design systems, accessibility, tokens | Specs, Components (React/Vue/SwiftUI/Flutter), Audits |
| **[staff-engineer](./staff-engineer/)** | **Principal Engineer** | Code, architecture, data migrations, performance, ADRs | Code, ADRs, Refactors, Migration plans |
| **[platform-engineer](./platform-engineer/)** | **Platform Engineer** | IaC, Kubernetes, CI/CD, observability, SRE, deploy | Terraform, K8s manifests, Pipelines, Runbooks, deploy evidence |
| **[security-engineering](./security-engineering/)** | **Security Engineer** | Threat modeling, supply chain, secrets, incidents | Threat models, security handoffs |
| **[ai-engineering](./ai-engineering/)** | **AI Engineer** | LLM apps: prompts, RAG, tools, guardrails, evals | Eval reports, guardrail specs |
| **[review-validation](./review-validation/)** | **Quality & Review** | Test strategy, verification, independent verdicts | Test reports, pass/pass-with-caveats/fail verdicts |
| **[skill-author](./skill-author/)** | **Skill Author** (repo-internal) | Creating or updating repository skills | Consistent skill packages and evals |

---

## 🔄 How They Work Together

### 1. **Product Engineering** → Defines *What & Why*
```
Input: Business vision, customer feedback, market data
Output: PRDs, Experiment designs, Prioritized roadmap, Success metrics
Handoff: → Design (specs), → Staff Eng (technical constraints), → Orchestration (DAG)
```

### 2. **Design Skill** → Defines *How It Looks & Feels*
```
Input: PRDs, User stories, Existing design tokens
Output: Component specs, Design tokens, Accessibility audits, Cross-platform components
Handoff: → Staff Eng (implementation specs), → Platform (design system as code)
```

### 3. **Staff Engineer** → Defines *How It Works*
```
Input: Specs, Architecture decisions, Security requirements
Output: Code, ADRs, Security reviews, Performance baselines, Refactoring plans
Handoff: → Platform (artifacts, containers), → Orchestration (validation tasks)
```

### 4. **Platform Engineer** → Defines *Where It Runs*
```
Input: Artifacts, Scaling requirements, SLOs
Output: Terraform modules, K8s manifests, CI/CD pipelines, Runbooks, Cost models
Handoff: → Staff Eng (deployment contracts), → Orchestration (deployment tasks)
```

### 5. **AI Engineering Company (root)** → Coordinates *The Whole Loop*
```
Input: Any build request
Output: Lifecycle run state, evidence ledger, gate decisions, close-out summary
Handoff: → All skills (phase instruction packs with compressed context)
```

### 6. **Review & Validation** → Verifies *It Actually Works*
```
Input: Build artifacts + acceptance criteria + test evidence
Output: Test reports, independent verdicts (pass / pass-with-caveats / fail)
Handoff: → Root orchestrator (gates), → Product (release acceptance)
```

---

## 🚀 Quick Start: Build a Feature End-to-End

### Install with GitHub CLI
The repository's `skills/` directory is a discovery index that points to canonical skill folders at the repository root. Install every discovered skill for GitHub Copilot with:
```bash
gh skill install Deityhub/ai-engineering-skills --all --agent github-copilot --scope user
```

To install one of the root-level skills explicitly (also supported without the discovery index):
```bash
gh skill install Deityhub/ai-engineering-skills ai-engineering-company/SKILL.md --agent github-copilot --scope user
```

To install from a local clone:
```bash
gh skill install --from-local /path/to/ai-engineering-skills --all --agent github-copilot --scope user
```

### Manual installs for clients without `gh skill`
Symlink any canonical skill folder into the client skills directory. Existing symlinks to root-level folders continue to work:
```bash
REPO_DIR="/path/to/ai-engineering-skills"

# Claude Code and GitHub Copilot user skill directories
mkdir -p "$HOME/.claude/skills" "$HOME/.copilot/skills"
ln -sfn "$REPO_DIR/ai-engineering-company" "$HOME/.claude/skills/ai-engineering-company"
ln -sfn "$REPO_DIR/ai-engineering-company" "$HOME/.copilot/skills/ai-engineering-company"

# Antigravity (global)
mkdir -p "$HOME/.gemini/config/skills"
ln -sfn "$REPO_DIR/ai-engineering-company" "$HOME/.gemini/config/skills/ai-engineering-company"

# For another skill or client, substitute its folder name and documented skills directory.
```

### Why `skills/` is a discovery index of symlinks

The Agent Skills specification discovers skills at `skills/<name>/SKILL.md`, while
this repository keeps each canonical skill directory at the repository root. The
`skills/` directory contains relative symlinks (for example
`skills/staff-engineer -> ../staff-engineer`) so both work at once.

**Trade-offs.** Git records each symlink as a small blob containing the target
path, and clones preserve them on macOS and Linux. On Windows this needs Developer
Mode (or `core.symlinks=true`) and a checkout that supports symlinks; otherwise the
index entries check out as plain text files pointing at the missing target, so a
Windows checkout without symlink support should install skills by explicit path
(`gh skill install Deityhub/ai-engineering-skills staff-engineer/SKILL.md ...`) or
by cloning and copying the directory. The alternative — making `skills/` canonical
by moving every skill directory into it — would keep `--all` discovery but break
everyone's existing root-level symlinks in `~/.claude/skills`, `~/.copilot/skills`,
and similar locations, and would invalidate all existing explicit-path installs.
The index was chosen as the least disruptive option.

### Scope-Tiered Execution (Cost & Latency Control)
`ai-engineering-company` routes requests proportionally so simple tasks don't trigger heavy ceremony:
- **Tier 1 (Fast-Path)**: Bugfixes / single-concern edits → route directly to 1 specialist skill. Skip the lifecycle; commit/PR/deploy still require human approval.
- **Tier 2 (Feature)**: Multi-file features → full lifecycle (`scripts/lifecycle.py`) with the capabilities the request implies (ui / security / ai / data) and 4 human gates.
- **Tier 3 (System)**: Cross-cutting systems → full lifecycle plus in-phase parallel decomposition (`run-dag.py`, `consensus.py`) with compressed handoffs.

### Example: "Add Real-Time Notifications"

```
┌────────────────────────────────────────────────────────────────────┐
│ USER: "Add real-time notifications with WebSocket and fallback"   │
└────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────────┐
│ AGENTIC ORCHESTRATION: Decomposes into DAG                        │
│                                                                     │
│  security_review ──┐                                               │
│  perf_baseline   ──┼──▶ implementation ──▶ integration_test ──▶ consensus
│  arch_review     ──┘         │                    │                 │
│                             ▼                    ▼                 │
│                      ┌─────────────┐         ┌─────────────┐      │
│                      │   DESIGN    │         │  PLATFORM   │      │
│                      │  (components│         │ (infra,     │      │
│                      │   tokens)   │         │  pipelines) │      │
│                      └─────────────┘         └─────────────┘      │
└────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────────┐
│ PARALLEL EXECUTION WITH VALIDATION                                 │
│                                                                     │
│  🔴 Security:  SAST, secrets, threat model → PASS                 │
│  🟡 Perf:     Baseline <50ms p99, budget met → PASS               │
│  🟢 Arch:     Zero cycles, boundaries clean → PASS                │
│  🔵 Code:     Implementation + tests (80% coverage) → PASS        │
│  🟣 Test:     Integration + contract tests → PASS                 │
│  🟠 Design:   Components + tokens + a11y audit → PASS             │
│  🟤 Infra:    TF plan + K8s manifests + pipeline → PASS           │
│                                                                     │
│  🤝 CONSENSUS: Weighted vote (Sec 30%, Arch 30%, Perf 20%, Test 20%)│
│  ✅ APPROVED → Human checkpoint for production deploy             │
└────────────────────────────────────────────────────────────────────┘
```

---

## 📁 Repository Structure

```
skills/
├── README.md                    # ← YOU ARE HERE
├── skills/                      # Discovery index (symlinks to canonical skill folders)
├── ai-engineering-company/      # Root orchestrator: lifecycle state machine, registry, gates
│   ├── SKILL.md
│   ├── universal-prompt.md
│   ├── references/ (7 files)
│   ├── scripts/ (8 files)
│   ├── assets/ (registry.json, schemas/, templates/)
│   └── tests/ (lifecycle state machine coverage)
│
├── product-engineering/         # Product strategy, discovery, experiments
│   ├── SKILL.md
│   ├── universal-prompt.md
│   ├── references/ (1 file)
│   └── scripts/ (1 file)
│
├── design-skill/                # UI/UX, tokens, accessibility, components
│   ├── SKILL.md
│   ├── universal-prompt.md
│   ├── references/ (9 files)
│   ├── scripts/ (6 files)
│   ├── evals/ (5 files)
│   └── assets/ (4 files)
│
├── staff-engineer/              # Code, architecture, security, performance
│   ├── SKILL.md
│   ├── universal-prompt.md
│   ├── references/ (7 files)
│   ├── scripts/ (6 files)
│   ├── tests/ (3 files)
│   ├── evals/ (5 files)
│   └── assets/templates/ (2 files)
│
├── platform-engineer/           # IaC, K8s, CI/CD, observability, SRE
│   ├── SKILL.md
│   ├── universal-prompt.md
│   ├── references/ (2 files)
│   ├── scripts/ (3 files)
│   ├── evals/ (2 files)
│   └── assets/templates/ (4 files)
│
├── review-validation/           # QA test strategy + independent verification
├── ai-engineering/              # Engineering guidance for AI systems
├── security-engineering/        # Security engineering guidance
└── skill-author/                # Shared structure and authoring guidance (repo-internal)
```

`agentic-orchestration` was dissolved into `ai-engineering-company` (see CHANGELOG): DAG runner,
consensus, checkpoints, and context compression now live in the root skill's `scripts/`.

---

## 🌐 Universal Portability

The `skill-author/` package documents the shared structure and validation expectations for new repository skills.

**Every skill works in ANY AI tool** — not just Goose.

### Copy the Universal Prompt
```bash
# Each skill has a universal-prompt.md with a "SYSTEM PROMPT — PASTE THIS" section
cat skills/product-engineering/universal-prompt.md
cat skills/design-skill/universal-prompt.md
cat skills/staff-engineer/universal-prompt.md
cat skills/platform-engineer/universal-prompt.md
cat skills/ai-engineering-company/universal-prompt.md
```

### Paste Into Your Tool
| Tool | Location |
|------|----------|
| **Claude Code** | `.claude/CLAUDE.md` |
| **Codex** | `AGENTS.md` |
| **Gemini** | System Instructions |
| **Cursor** | Settings → Rules for AI |
| **Copilot** | `.github/copilot-instructions.md` |
| **Any CLI** | Prepend to prompt |

### Deterministic Scripts (Run Anywhere)
```bash
# All scripts: Python 3.10+, zero external deps
python ai-engineering-company/scripts/lifecycle.py init "Add notifications" --repo . --capabilities ui
python product-engineering/scripts/generate-prd.py --context "Add notifications"
python design-skill/scripts/audit-accessibility.py --file Component.tsx
python staff-engineer/scripts/scan-security.py --dir ./src
python platform-engineer/scripts/validate-terraform.py --path ./infra
python ai-engineering-company/scripts/compress-context.py --review report.md --level L3 --budget 3000
```

---

## 🧪 Evaluation & Quality

The repository includes **evals** (YAML test cases) for validation:

```bash
python3 scripts/validate-skills.py
python3 scripts/run-evals.py
python3 scripts/verify-docs.py
```

Every eval uses the same YAML fields: `name`, `description`, `category`,
`priority`, `input`, `expected`, and `success_criteria`. `input` describes the
test prompt/data, `expected` captures the expected result or assertions, and
`success_criteria` lists the conditions for passing. The runner validates and
classifies evals as script-backed or model-dependent. An optional `harness`
maps relative setup files, an in-repository Python script, a list of CLI
arguments, and JSON-path assertions; only those declared script checks are
executed. Evals without a harness remain model-dependent and are not run or
reported as passed. `verify-docs.py` checks that
CLI options documented in each skill guide are supported by the referenced
script's `--help` output; CI runs the same check.

---

## 📄 License

All skills: **MIT License** — Use freely in any project, commercial or personal.

---

## 🤝 Contributing

1. Follow [`skill-author`](./skill-author/) for the complete house structure: `SKILL.md`, `universal-prompt.md`, `README.md`, `PORTABILITY.md`, `references/`, `scripts/`, `evals/`, `assets/`, and `LICENSE.txt`.
2. Universal prompts must work in ANY AI tool
3. Scripts must be deterministic Python 3.10+ with zero required dependencies
4. Evals must follow the documented schema and have clear success criteria
5. Templates must be production-ready
6. See [versioning and releases](./docs/versioning.md) for semantic version tags and pinned installs.

---

## 🎓 Philosophy

> **We don't build features. We build a company that builds features.**

Each skill is a **specialized role** with deep expertise. The **orchestration layer** coordinates them into an **agentic loop** that:
- Decomposes complex work
- Executes in parallel with validation
- Achieves consensus through weighted voting
- Compresses context for clean handoffs
- Includes human checkpoints for irreversible decisions
- Traces everything for observability

**This is how modern software gets built.** 🚀