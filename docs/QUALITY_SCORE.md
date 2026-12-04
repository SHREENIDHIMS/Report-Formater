# Quality Document

A quality snapshot for each product domain and architectural layer. Grades codebase health
over time — distinct from the evaluator rubric, which grades one session's output.

**Update cadence:** after each significant session, or before starting a new phase of work.

**Grading scale:**

- **A**: all verification passing, clean architecture, agent-legible, stable tests
- **B**: verification passing, mostly clean, minor gaps
- **C**: partially working, known gaps, some code hard for agents to understand
- **D**: not working, or major structural issues

---

## Product Domains

| Domain | Grade | Verification | Agent Legibility | Test Stability | Key Gaps | Last Updated |
| --- | --- | --- | --- | --- | --- | --- |
| api | B | 3/3 passing | n/a (no automated signal) | n/a (no automated signal) | - | 2026-12-04 |
| api+web | B | 1/1 passing | n/a (no automated signal) | n/a (no automated signal) | - | 2026-12-04 |

## Architectural Layers

| Layer | Grade | Boundary Enforcement | Agent Legibility | Key Gaps | Last Updated |
| --- | --- | --- | --- | --- | --- |
| (no layers configured — set `architecture.layers` in hx.config.json) | - | - | - | - | - |

## Benchmark Snapshots

<!-- Populated by `hx bench --variant <baseline|improved|simplified> --repeat N`. -->

| Date | Harness Variant | Completion Rate | Retries | Defects Before Review | Notes |
|------|-----------------|------------------|---------|------------------------|-------|
| | | | | | |

## Simplification Log

<!-- Record ablation results here: remove a harness component, run the benchmark, compare. -->

| Date | Component Removed | Outcome | Decision |
|------|-------------------|---------|----------|
| | | | |

## Change History

### 2026-12-04

- Changes: regenerated Product Domains and Architectural Layers from feature status, evaluator verdicts, and rule violations (`hx quality update`).
- Domains promoted: -
- Domains demoted: -

### 2026-12-04

- Changes: regenerated Product Domains and Architectural Layers from feature status, evaluator verdicts, and rule violations (`hx quality update`).
- Domains promoted: api (D -> B)
- Domains demoted: -

### 2026-12-04

- Changes: regenerated Product Domains and Architectural Layers from feature status, evaluator verdicts, and rule violations (`hx quality update`).
- Domains promoted: -
- Domains demoted: -
