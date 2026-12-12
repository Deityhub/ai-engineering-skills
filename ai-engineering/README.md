# AI Engineering Skill

LLM application engineering for prompts, RAG, tool calling, guardrails, model routing, evaluation, and cost/latency budgets.

```bash
load_skill("ai-engineering")
python3 scripts/score-prompt.py --help
python3 scripts/check-guardrails.py --help
python3 scripts/eval-retrieval.py --help
python3 scripts/estimate-llm-cost.py --help
```

## Scripts

```bash
python3 scripts/score-prompt.py --results results.json --baseline baseline.json --format markdown
python3 scripts/check-guardrails.py --input outputs.jsonl --format json
python3 scripts/eval-retrieval.py --queries queries.jsonl --format markdown
python3 scripts/estimate-llm-cost.py --input-tokens 100000 --output-tokens 20000 --input-price 1.25 --output-price 5.00
```
