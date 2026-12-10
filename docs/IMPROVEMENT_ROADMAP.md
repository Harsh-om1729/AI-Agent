# AI-Agent / DSA Guide — Improvement Roadmap

This roadmap is based on the repository structure and existing modules. It intentionally prioritizes reliability and student value over adding fashionable features.

## P0 — Reliability and release confidence

- [x] Add a root README with setup, configuration, architecture and test instructions.
- [x] Add GitHub Actions CI to run the existing test suite on pushes and pull requests.
- [ ] Confirm the full test suite passes on Python 3.11 and 3.12; fix failures before merging.
- [ ] Add a health/readiness endpoint that reports application and database readiness without exposing secrets or internal connection strings.
- [ ] Audit Vercel deployment persistence. Use managed PostgreSQL for durable user data; do not rely on ephemeral serverless filesystem writes.
- [ ] Add structured logging with request IDs; redact tokens, passwords, prompts containing personal data and provider credentials.
- [ ] Review every code-execution path for provider-side timeouts, source-size limits, output limits and per-user quotas.

## P1 — Make the learning experience more useful

- [ ] **Learning dashboard:** show solved questions, attempted questions, accuracy, topic-wise progress and recent activity using existing progress data.
- [ ] **Weak-topic recommendations:** recommend the next 3–5 questions based on low accuracy and recent mistakes, not just random question selection.
- [ ] **Spaced revision:** schedule previously solved or missed questions for review (for example, 1, 3, 7 and 14 days). Let users mark a question as easy, medium or difficult.
- [ ] **Hint ladder:** let a learner request a conceptual hint, then an approach hint, then pseudocode, and only then a full explanation. Preserve a practice-first default.
- [ ] **Submission history:** save language, submission status, runtime, memory and timestamp where the execution provider returns them.
- [ ] **Progress persistence:** ensure user progress, notes and revision state are tied to the authenticated account and survive deployment restarts.

## P2 — Improve AI quality and trust

- [ ] Create a small, versioned evaluation dataset for common DSA questions and expected explanation properties.
- [ ] Evaluate generated answers for correctness, relevance, complexity analysis and whether hints reveal too much.
- [ ] Include retrieved source/problem references in explanations when available; distinguish retrieved facts from model-generated suggestions.
- [ ] Add a clear fallback message when all model providers fail. Do not silently return fabricated or stale content.
- [ ] Track provider latency, error rate, fallback rate and token/cost estimates without storing secrets.
- [ ] Add prompt-injection tests for user-provided problem statements, notes and retrieved text.

## P3 — Coding workspace and accessibility

- [ ] Verify the supported language list against the actual Judge0 language IDs and UI selector. Add C only after end-to-end verification.
- [ ] Show compile errors, runtime errors, timeouts and wrong answers as distinct states.
- [ ] Add keyboard shortcuts, visible focus states, accessible labels and mobile layout checks.
- [ ] Add a small set of sample problems with verified test cases for smoke testing.
- [ ] Add empty, loading, retry and offline/error states to the main workflows.

## P4 — Portfolio and maintainability

- [ ] Add screenshots and a short demo video to the README.
- [ ] Add an architecture diagram showing browser → FastAPI → services → LLM/RAG/database/Judge0.
- [ ] Document database schema and migrations; introduce a migration tool before schema changes become frequent.
- [ ] Add a release checklist and semantic version tags.
- [ ] Add dependency update and secret scanning workflows.
- [ ] Publish a short technical write-up explaining the RAG pipeline, provider fallback, code execution boundary and evaluation strategy.

## Suggested implementation sequence

| Sprint | Deliverable | Acceptance criteria |
|---|---|---|
| 1 | CI + documentation | CI is green; a new contributor can run the app from README |
| 2 | Reliability | Health checks, structured logs, persistence verified, code-run limits tested |
| 3 | Learning dashboard | Progress metrics match stored submissions and attempts |
| 4 | Revision + hints | Review queue works; hint levels do not reveal the full solution prematurely |
| 5 | AI evaluation | A repeatable evaluation report measures answer quality and regressions |
| 6 | Portfolio polish | Screenshots, architecture diagram, demo and deployment notes are current |

## Definition of done

A feature is not complete just because it appears in the UI. It should have:
1. A clear student problem it solves.
2. A backend contract and validation where applicable.
3. Loading, empty, error and success states.
4. Automated tests for core behaviour.
5. Persistence and authorization checks for user data.
6. Documentation describing setup and limitations.
