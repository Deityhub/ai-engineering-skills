# Agentic Orchestration Skill — Portability Guide

## Universal Prompt
Copy `/skills/agentic-orchestration/universal-prompt.md` into **any** AI tool:
- **Claude Code**: `.claude/CLAUDE.md` or project `CLAUDE.md`
- **Codex**: `AGENTS.md`
- **Gemini**: System Instructions
- **Cursor**: Settings → Rules for AI
- **Copilot**: `.github/copilot-instructions.md`
- **Goose**: `load_skill("agentic-orchestration")`

## References (Portable Markdown)
All files in `/references/` are plain Markdown — readable anywhere:
- `orchestration-patterns.md` — DAG design, agent registry, coordination
- `delegation-protocols.md` — Task contracts, handoff formats, checkpoints
- `validation-frameworks.md` — Schema, policy, critic, mutation testing
- `consensus-protocols.md` — Weighted voting, quorum, conflict resolution
- `context-management.md` — Compression algorithms, relevance scoring
- `observability.md` — Tracing, metrics, debugging agent systems
- `frameworks.md` — LangGraph, AutoGen, CrewAI, custom patterns

## Scripts (Python 3.10+, Zero External Deps for Core)
```bash
# All scripts run with: python3 script.py [args]

# Task decomposition → DAG
python3 scripts/decompose-task.py --task "Add real-time notifications" --context ./spec.md

# DAG execution with command-backed agents and an explicit approval gate
python3 scripts/coordinate-agents.py --dag dag.json --agents-dir ./agents --state run-state.json
python3 scripts/coordinate-agents.py --dag dag.json --agents-dir ./agents --state run-state.json --approve-checkpoint consensus

# Consensus voting
python3 scripts/consensus.py --votes votes.json --weights weights.yaml --quorum 0.66

# Context compression for handoffs
python3 scripts/compress-context.py --review full_context.md --level L3 --budget 3000 --output handoff.md

# Output validation pipeline
python3 scripts/validate-output.py --output agent_output.json --schema output_schema.json --policies ./policies

# Human-in-the-loop checkpoints
python3 scripts/checkpoint.py --type approval --context checkpoint_context.md --timeout 4h --output checkpoint.json
python3 scripts/checkpoint.py --resume checkpoint.json --decision approve
```

`coordinate-agents.py` runs commands supplied in DAG nodes or in
`<agent_type>.json` files under `--agents-dir`; it does not call an AI service.
Checkpoint nodes pause until explicitly approved with `--approve-checkpoint`.

### Script Capabilities Without External Tools
| Script | Fallback If Tool Missing |
|--------|-------------------------|
| `decompose-task.py` | Built-in planning prompts, outputs DAG JSON |
| `coordinate-agents.py` | Topological subprocess execution with explicit checkpoint approvals |
| `consensus.py` | Pure Python weighted voting, quorum, conflict resolution |
| `compress-context.py` | Relevance scoring + truncation (shared with other skills) |
| `validate-output.py` | Common JSON Schema constraints plus JSON policy rules |
| `checkpoint.py` | Local JSON approval checkpoint creation, timeout, and resume |

## Goose-Native Features (Bonus)
When loaded in Goose (`load_skill("agentic-orchestration")`):
- **Progressive disclosure**: Only SKILL.md loads initially; references/scripts load on demand
- **Agentic delegation**: Use `delegate` tool with `source: "agentic-orchestration"` for orchestrating subagents
- **Context compression**: `scripts/compress-context.py` compresses handoffs to <3000 tokens

## Minimal Viable Usage (Any AI)
```markdown
# Paste this into any AI tool's system prompt:

You are an Agentic Orchestration Engineer. Design multi-agent systems that:
1. Decompose tasks into DAGs with clear contracts
2. Execute agents in parallel with validation
3. Achieve consensus through weighted voting
4. Compress context for handoffs (≤3000 tokens)
5. Include human-in-the-loop checkpoints
6. Trace everything for observability

Apply patterns from references/ for orchestration, delegation, validation, consensus, context management.
```

## Skill Package (`.skill` file)
```bash
cd /Users/deityhub/work/skills/agentic-orchestration
tar -czf ../agentic-orchestration.skill *
```
Import in Goose: `load_skill("agentic-orchestration.skill")`

## Version Compatibility
| Component | Minimum Version |
|-----------|----------------|
| Python | 3.10 |
| LangGraph | 0.1+ (optional) |
| AutoGen | 0.2+ (optional) |
| CrewAI | 0.1+ (optional) |
| Goose | 1.0 (for native features) |
| Any AI tool | System prompt support |