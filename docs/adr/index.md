# Architecture Decision Records (ADR) Index

This directory contains Architecture Decision Records for the OrangeHRM Test Framework.

Each ADR documents a significant architectural decision, its context, and consequences.

---

## ADR Template

```markdown
# ADR-NNN: Title

## Status
[Proposed | Accepted | Superseded | Deprecated]

## Context
What is the issue that we're seeing that is motivating this decision or change?

## Decision
What is the change that we're proposing and/or doing?

## Consequences
What becomes easier or more difficult to do because of this change?

### Positive
- ...

### Negative
- ...

### Neutral
- ...

## Alternatives Considered
What other options were evaluated?

## References
- Links to related issues, PRs, documents
```

---

## Recorded Decisions

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| [001](001-no-implicit-waits.md) | No Implicit Waits — Explicit Waits Only | Accepted | 2026-12-01 |
| [002](002-faker-uuid-employees.md) | Faker + UUID for Collision-Free Test Data | Accepted | 2026-12-01 |
| [003](003-destructive-gate.md) | Explicit Destructive Test Gate | Accepted | 2026-12-01 |
| [004](004-secret-redaction.md) | Centralized Secret Redaction in Logs | Accepted | 2026-12-01 |
| [005](005-page-object-model.md) | Page Object Model with Intent-Revealing Methods | Accepted | 2026-12-01 |
| [006](006-unified-artifact-policy.md) | Unified Artifact Retention Policy | Accepted | 2027-01-01 |
| [007](007-assertive-cleanup.md) | Assertive Cleanup Verification | Accepted | 2027-01-01 |
| [008](008-preflight-health-check.md) | Pre-Flight Health Check at Session Start | Accepted | 2027-01-01 |

---

## How to Add a New ADR

1. Copy `template.md` to `NNN-short-title.md` (next number)
2. Fill in all sections
3. Set status to `Proposed`
4. Discuss in PR
5. Update status to `Accepted` when merged
6. Add entry to this index

---

## When to Create an ADR

Create an ADR for any decision that:
- Affects multiple components or modules
- Is difficult to reverse
- Has significant trade-offs
- Sets a precedent for future work
- Would surprise a new contributor

Examples:
- New architectural pattern
- Technology/framework selection
- Cross-cutting concern handling (logging, config, security)
- Major refactoring approach
- Breaking API changes

---

## Related Documents

- [Architecture Overview](ARCHITECTURE.md)
- [Test Strategy](TEST_STRATEGY.md)
- [Contributing Page Objects](CONTRIBUTING_PAGES.md)
- [Troubleshooting](TROUBLESHOOTING.md)