# Task 2 - Gap Classification With Hallucination Guard

This repository implements **Path A** from the instruction:

- a deterministic offline classifier trained on seeded synthetic data
- an explicit rules store in `rules/rules.yaml`
- a strict post-processor that rejects invalid actions, invalid evidence refs, and invalid rationale references

## Layout

- `model/` classifier, rules loader, guard, and recommender
- `rules/` explicit rules store
- `eval/` eval set, report generator, and generated report
- `tests/` pytest suite
- `examples/` one worked example for each action enum value

## Setup

The implementation uses only the Python standard library plus:

- `pytest`

No API key is required. Tests do not call the network.

## Commands

Run tests:

```bash
cd Task4
pytest -v
```

Generate the evaluation report:

```bash
cd Task4
python3 eval/run_eval.py
```

## Guardrail behavior

The guard is mandatory and enforced after the classifier output is assembled.

If any of these happen:

- action outside the fixed enum
- evidence ref not present in `rules/rules.yaml`
- empty evidence refs
- rationale longer than 280 chars
- rationale mentions a rule or precedent not present in the validated evidence refs

the output is dropped and replaced with:

- `recommended_action = MANUAL_REVIEW`
- `confidence <= 0.5`
- `evidence_refs = ["RULE_GUARDRAIL_REJECT_v1"]`

## Path A note

Because this is Path A, there is no external LLM call and no API-key dependency. The proof log therefore shows the required alternate event:

- `model-confidence-too-low -> MANUAL_REVIEW`
