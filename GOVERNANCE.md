# Governance & Decision Framework

**Owner:** Marcus Dias  
**Last Updated:** 2026-04-13  
**Type:** Operating System

---

## Role Definitions (Single-Owner Model)

You wear all hats. Here's how each perspective makes decisions:

### 1. Project Manager (PM) Perspective

**Responsibility:** Scope, timeline, resource allocation

**Questions PM Asks:**
- Is this within 4-week Phase 1 scope?
- Are we on track for 2026-05-12 release?
- Does this de-risk or add risk?

**PM Veto:** "Out of scope for Phase 1" → moves to Phase 2 backlog

**PM Approvals:**
- Week 1 delivery: MemoryGraph server running
- Week 2 delivery: Skill 1 tested in 2 projects
- Week 3 delivery: Agent coordination working
- Week 4 delivery: v0.1.0 released

### 2. Kanban Coach Perspective

**Responsibility:** Flow, WIP limits, continuous delivery

**Kanban Rules:**
- Max 3 features in progress simultaneously
- Each feature = 1 week sprint
- Blocked items logged, not hidden
- Flow metrics tracked (cycle time, throughput)

**Kanban Metrics (Measure Weekly):**
```
Cycle Time:        days from feature/ → main
Throughput:        features/week
WIP Blocker Rate:  % time features blocked
Handoff Count:     (should be 1: you)
```

**Kanban Veto:** "WIP limit exceeded" → pause new work

**Kanban Board:**
```
Backlog | To-Do | In-Progress (Max 3) | Review | Done
```

### 3. SAFe Agilist Perspective

**Responsibility:** Program-level alignment, release planning, dependencies

**SAFe Questions:**
- Does this align with broader portfolio (FaqZap, OrchaI, etc)?
- Are there cross-project dependencies?
- Is this a Feature or Epic?

**Feature Hierarchy:**
```
Epic:     Memory Graph System (Phase 1-4)
Feature:  memory-graph-suggester (Week 2)
Story:    "Detect if server running at localhost:3001"
```

**SAFe Artifacts:**
- Quarterly Roadmap (this document)
- PI Planning (4-week sprints)
- Release Train (main branch releases)

**SAFe Veto:** "Breaks cross-project alignment" → redesign

### 4. PO Harness Perspective

**Responsibility:** Feature scope, acceptance criteria, MVP definition

**PO Questions:**
- Is this a MVP or over-engineered?
- What's the smallest version that delivers value?
- Can users disable this safely?

**Acceptance Criteria Template:**
```gherkin
Feature: memory-graph-suggester

Scenario: Server is running
  Given MemoryGraph server at localhost:3001
  When agent loads
  Then server status is reported as "healthy"
  And no installation prompt shown

Scenario: Server is NOT running
  Given MemoryGraph server is down
  When agent loads
  Then user sees "Install MemoryGraph? [yes/no]"
  And install instructions are provided
  And agent continues with fallback (flat memory)
```

**PO Veto:** "Scope creep detected" → move to next phase

### 5. Architect Perspective

**Responsibility:** Technical decisions, API design, sustainability

**Architect Questions:**
- Does this fit the MCP delegation pattern?
- Is this reversible?
- Does this create lock-in?
- What's the upgrade path?

**Architecture Decision Record (ADR):**
Every decision logged in `docs/DECISIONS.md`:
```markdown
## ADR-001: Use SQLite not Neo4j for Phase 1

### Context
Need fast feedback loop, zero infra overhead

### Decision
Start with SQLite, upgrade path to Neo4j

### Consequences
- Easy to setup (✅)
- Clear migration script (✅)
- No vendor lock-in (✅)
- Latency target <5ms achievable with both (✅)

### Alternatives Rejected
- Embedded Grafeo: Smaller community, less tested
- Cloud Zep: Vendor lock-in, increases cost
```

**Architect Veto:** "Creates technical debt" → redesign

---

## Decision Framework: When You Get Stuck

Use this flowchart when a decision is unclear:

```
Decision needed?
  ├─ Scope/timing → ASK PM (is this in Phase 1?)
  ├─ Flow/WIP → ASK Kanban Coach (can we start this?)
  ├─ Alignment → ASK SAFe Agilist (does this fit roadmap?)
  ├─ Feature viability → ASK PO (is MVP clear?)
  └─ Technical viability → ASK Architect (is this sustainable?)

Multiple hats conflict?
  → CONSENSUS wins (all 5 agree, or decision changes)
```

### Conflict Resolution

If PM says "Go" but Architect says "No":

1. **Document the conflict** in DECISIONS.md
2. **Agree on experiments:**
   - "Let's spike for 2 days"
   - "Let's test the idea in OrchaI first"
3. **Revisit after data**
4. **Consensus wins** (all 5 hats must be okay to proceed)

---

## Git Workflow & Approvals

### Branch Strategy

```
main
  ↑
  ├─ release/v0.1.0  (hotfixes only)
  │
develop
  ↑
  ├─ feature/memory-graph-suggester (Week 2)
  ├─ feature/semantic-search-agent (Week 3)
  └─ feature/memory-audit-validator (Week 3)
```

### Approval Gates

| Gate | Who Approves | Questions |
|------|--------------|-----------|
| **PR: feature/ → develop** | Architect + Kanban Coach | "Does this fit design? WIP OK?" |
| **Sprint Review** | PM + PO | "Does this meet acceptance criteria?" |
| **Release: develop → main** | All 5 hats | "Ready for production?" |

### Pre-Merge Checklist

Every PR must pass (self-checklist):

```markdown
## ✅ Self-Review Checklist (before PR)

### PM Perspective
- [ ] Feature within Phase 1 scope
- [ ] Estimated effort <5 days
- [ ] No scope creep

### Kanban Coach
- [ ] WIP limit respected (max 3)
- [ ] No blocked dependencies
- [ ] Feature can be delivered in 1 sprint

### PO Harness
- [ ] Acceptance criteria defined (gherkin format)
- [ ] MVP version (not gold-plated)
- [ ] Backward compatible or breaking change noted

### Architect
- [ ] Follows MCP delegation pattern
- [ ] No vendor lock-in
- [ ] Upgrade path defined
- [ ] Code is maintainable (not clever)

### SAFe Agilist
- [ ] Feature connects to broader roadmap
- [ ] No cross-project dependencies introduced
- [ ] Release notes prepared

## Before Clicking "Create PR"
- [ ] Branch name follows `feature/descriptive-name`
- [ ] Commit message is clear (Conventional Commits)
- [ ] Tested locally + in ≥1 project
- [ ] Documentation updated
- [ ] No debug code/console.log
```

---

## Ceremonies & Cadence

### Daily
- **Stand-in (Solo Standup):** 5 min check-in
  - What did I do yesterday?
  - What am I doing today?
  - Blockers?

### Weekly (Every Friday 4 PM)
- **Sprint Review:** 30 min
  - Demo what's done
  - Discuss blockers
  - Plan next week

### Every 4 Weeks (2026-05-12)
- **Release Review:** 1 hour
  - Metrics review (token savings, latency, uptime)
  - Phase retrospective
  - Phase 2 planning

---

## Metrics & Health Checks

### Phase 1 Success Metrics

| Metric | Target | Measurement | Who Owns |
|--------|--------|-------------|----------|
| **Delivery** | On time | Release date | PM |
| **Flow** | Cycle time <7 days | Git history | Kanban Coach |
| **Quality** | No prod incidents | Uptime logs | Architect |
| **Value** | Token reduction ≥80% | Audit before/after | PO |
| **Alignment** | ≥2 projects using | Integration tests | SAFe Agilist |

### Weekly Metrics Review (Friday)

```bash
# Run this every Friday
./scripts/metrics-report.sh
```

Output:
```
PHASE 1 HEALTH (Week X/4)
├─ Schedule: ON TRACK (X/4 weeks done, features delivered)
├─ Flow: HEALTHY (cycle time avg 3 days, WIP 2/3)
├─ Quality: HEALTHY (uptime 99.8%, 0 incidents)
├─ Value: TRACKING (token baseline established)
└─ Overall: ✅ GREEN
```

---

## Escalation Policy

**When to escalate:** You don't have time/energy to continue

**Escalation options:**
1. **Pause Phase 1** — move deadline to next month
2. **Reduce Scope** — ship v0.1.0 with Skills 1-2 only (no Agent)
3. **Get Help** — hire contractor for Skill 3 or Agent 1
4. **Ask for Feedback** — post progress in your team/community

**Escalation Template:**
```markdown
## Escalation: [Issue Name]

**What:** Description of blocker
**Since:** How long stuck
**Impact:** Phase 1 delay of X days
**Options:**
- [ ] Pause Phase 1
- [ ] Reduce scope (details)
- [ ] Get help (need X hours)
- [ ] Other

**Preferred:** [your choice]
```

---

## Review & Update Cycle

This governance document should be:
- **Reviewed:** Every 4 weeks (end of Phase 1)
- **Updated:** If roles change or new conflicts emerge
- **Archived:** Version dated, old versions kept for reference

**Last Review:** 2026-04-13  
**Next Review:** 2026-05-12 (Phase 1 retrospective)

---

## Questions & Examples

### Q: Can I skip a ceremony?
**A:** Stand-ups (no), Sprint Reviews (no), Release Reviews (no). They're your "truth" as a solo operator.

### Q: What if I disagree with myself (hat conflict)?
**A:** Common! Document it in DECISIONS.md and spike the risky part before full commitment.

**Example:**
```markdown
## ADR-002: MCP Protocol vs Embedded Tools

**Architect says:** "Embedded is simpler"
**PO says:** "MCP means easier to upgrade"

**Resolution:** Spike both for 2 days in Week 1.
Test MCP with MemoryGraph, test embedded with direct lib.
Metrics: token cost, latency, complexity.

Result: MCP wins (92% token reduction from delegation alone).
```

### Q: Can I add features mid-sprint?
**A:** Only if they fit within 5-day effort AND don't exceed WIP limit.

**Example:** "While building Skill 1, I found we need `docs/INSTALLATION.md`"
- PM: Is this essential? (Yes)
- Kanban Coach: Fits in sprint? (Yes, 4 hours)
- Architect: Does this create debt? (No, it's doc)
→ **GO**, add to feature branch

### Q: What if I miss a deadline?
**A:** Don't hide it. Escalate Friday afternoon:

```markdown
## Status: Week 2 Delay (Feature: memory-graph-suggester)

Reason: Integration with GSD took 2 days (vs estimated 1)

Options:
1. Slip Phase 1 to 2026-05-19 (1 week)
2. Ship Skill 1 as MVP (without full integration), continue in Phase 2
3. Work weekend (not recommended)

Preferred: Option 1 (maintain quality)
```

---

## Approval & Sign-Off

**This governance is active as of:** 2026-04-13

**Reviews:**
- [ ] Week 1 review: Any adjustments needed?
- [ ] Week 2 review: Is WIP limit working?
- [ ] Week 3 review: Any role conflicts?
- [ ] Phase 1 retrospective (2026-05-12): Update for Phase 2?

You're good to go! 🚀
