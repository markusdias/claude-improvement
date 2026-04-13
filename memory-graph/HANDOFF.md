# HANDOFF: Phase 2 Development Sprint 1

**Status:** Ready to Code  
**When:** Week 5 (2026-04-21 to 2026-04-25)  
**Goal:** Implement `bootstrap_project()` MCP tool (ingest + compile → 50-200 memories + wiki markdown)  
**Project:** `/Volumes/HDextMacMini/projetos-DEV/claude-improvement/memory-graph`

---

## Context: What Are We Building?

### Karpathy's LLM Wiki Pattern

From Andrej Karpathy (2024):

> "Building personal knowledge bases using LLMs: Raw data → LLM compiler → Wiki (markdown, organized) → Q&A + Linting"
>
> **Key insight:** Instead of RAG (retrieve raw chunks), build persistent wiki that synthesizes, cross-references, and compounds. Wiki gets richer with each query.
>
> **Layers:**
> 1. **Raw sources** (immutable) — articles, papers, images, git history, docs
> 2. **Wiki** (LLM-maintained) — markdown files, concepts, entities, relationships
> 3. **Operations** — Ingest, Query, Lint (health checks)

### Our Adaptation for Projects (Phase 2)

```
Project sources (git, docs, code) 
  ↓ [bootstrap_project() — new MCP tool]
Memory.db + wiki/ markdown (Obsidian-ready)
  ↓ [semantic-search-agent — existing, reused]
Developer context (Q&A against wiki)
```

**Phase 1** ✅ Done: Semantic storage (memory.db, MCP delegation)  
**Phase 2** 🚀 This sprint: Project memory bootstrap (ingest + compile → wiki)  
**Phase 3** (Future): Live sync, IDE mode, cross-project patterns

---

## What You're Implementing (Sprint 1, Week 5)

### High-Level Goal
```bash
$ memory-graph bootstrap /path/to/faqzap --mode=retroactive

✅ Analyzes: 87 commits + 5 docs + code signals
✅ Creates: 157 memories in memory.db (tagged: project=faqzap)
✅ Generates: wiki/ (index.md + concepts/*.md, Obsidian-ready)
✅ Duration: <30 seconds
```

### Architecture (What Gets Built)

```
New Python modules in mcp-server/:
├── bootstrap_project.py          (150 lines) — main orchestrator
├── ingest_engine.py              (200 lines) — git + docs + code analysis
├── wiki_generator.py             (200 lines) — markdown creation
└── utils.py                      (100 lines) — helpers

New files:
├── mcp-server/tests/test_*.py    (tests, ~200 lines total)
├── scripts/test-bootstrap.sh     (real project test)
└── examples/bootstrap_example.md (sample output)
```

### Data Flow

```
1. INGEST (parallel)
   GitAnalyzer → parse last 100 commits (or 12 months)
   DocsAnalyzer → read README, ARCHITECTURE.md, docs/, CLAUDE.md, CHANGELOG.md
   CodeSignalAnalyzer → extract dependencies, Dockerfile signals, TODOs/FIXMEs
   
2. COMPILE (sequential)
   Deduplicate → remove similar memories, boost confidence
   Extract relationships → link memories (causal, context, learning, similarity)
   Score confidence → 0.3-1.0 per memory
   
3. WIKI GENERATION
   Create index.md (master catalog, <50 lines)
   Create concepts/*.md (one per domain, <100 lines each)
   Create entities/, decisions/, warnings/ directories
   
4. STORAGE
   Store memories in memory.db (via existing memory-orchestrator MCP tool)
   Save markdown files to wiki/ directory
   Return summary (157 memories, 18.5 seconds, etc)
```

---

## Key Decisions (5-Role Consensus)

### Sources to Ingest
✅ **Everything:** git (12 months retroactive or 100 commits new), README, ARCHITECTURE.md, docs/, CLAUDE.md, CHANGELOG.md, code comments (TODOs), config files (package.json, Dockerfile)

### Context Window Strategy
✅ **Multi-layer index:** Master index.md (<50 lines) → concept pages (<100 lines each) → full memories in memory.db. Dev queries load ~2KB (1 concept page), not 500KB (all memories).

### Obsidian Integration
✅ **Phase 2: View-only.** wiki/ is read-only generated markdown. Dev browses in Obsidian (graph view, backlinks, search). IDE mode (editable) deferred to Phase 3.

### Bootstrap Triggers
✅ **Hybrid:** 
- Auto-offer: First session in new project → "Bootstrap context?"
- On-demand: Dev runs `memory-graph bootstrap` manually
- Auto-detect: Phase 3 (future) — detect new commits, suggest re-bootstrap

---

## Documents You Have (Detailed Reference)

In `/memory-graph/`:

1. **PHASE_2_ROADMAP.md** (300 lines)
   - Overview connecting Karpathy → memory-graph
   - Developer experience (how to use)
   - Week-by-week timeline

2. **PHASE_2_KARPATHY_SYNTHESIS.md** (1800 lines)
   - 5-role perspective on each decision (PM, Coach, Agilist, PO, Arch)
   - Strategic analysis (why these choices)
   - Consensus sign-off
   - ⚠️ **Read if debating trade-offs**

3. **PHASE_2_ARCHITECTURE_DIAGRAM.md** (800 lines)
   - Visual flows (ingest → compile → query → lint)
   - Swimlane diagrams
   - Obsidian integration examples
   - Retroactive bootstrap scenario
   - ⚠️ **Read if confused about data flow**

4. **MCP_BOOTSTRAP_SPEC.md** (500 lines)
   - Complete API specification (input/output schema)
   - Implementation pseudocode
   - Context window management strategy
   - Tests + deployment checklist
   - ⚠️ **Reference while coding**

5. **SPRINT_1_IMPLEMENTATION_PLAN.md** (400 lines)
   - Day-by-day tasks (Mon-Fri)
   - File structure
   - Deliverables per day
   - Definition of Done
   - ⚠️ **Your task list for this sprint**

---

## Your Sprint 1 Task List (Week 5)

### Monday-Tuesday: Ingest Engine
```python
# mcp-server/ingest_engine.py (200 lines total)

class GitAnalyzer:
    def analyze(self) -> List[Memory]:
        # Parse git log (last 100 commits OR 12 months)
        # Extract decisions from commit messages
        # Score confidence 0.3-1.0
        # Return list of Memory objects (type=decision, pattern, warning, etc)

class DocsAnalyzer:
    def analyze_readme(self) -> List[Memory]
    def analyze_architecture(self) -> List[Memory]
    def analyze_changelog(self) -> List[Memory]
    def analyze_claude_md(self) -> List[Memory]

class CodeSignalAnalyzer:
    def extract_dependencies(self) -> List[Memory]
    def extract_deployment_signals(self) -> List[Memory]
    def extract_code_annotations(self) -> List[Memory]  # TODOs, FIXMEs
```

**Goal:** By EOD Tuesday, have 50-200 raw memories extracted from FaqZap

### Wednesday: Compilation
```python
# mcp-server/bootstrap_project.py (150 lines total)

def deduplicate_memories(memories: List[Memory]) -> List[Memory]:
    # Remove >85% semantic duplicates
    # Boost confidence of survivors

def extract_relationships(memories: List[Memory]) -> List[Relationship]:
    # Link memories by type (causal, context, learning, similarity)

def bootstrap_project(project_path: str, mode: str) -> Dict:
    # Orchestrate: ingest → deduplicate → relate → store
```

**Goal:** By EOD Wednesday, 157 memories deduplicated + 143 relationships created

### Thursday: Wiki Generation
```python
# mcp-server/wiki_generator.py (200 lines total)

def generate_index(memories: List[Memory]) -> str:
    # Create index.md (master catalog, <50 lines)

def generate_concept_pages(memories: List[Memory]) -> Dict[str, str]:
    # For each domain: concepts/{domain}.md (<100 lines)

def save_wiki(wiki_pages: Dict[str, str], wiki_output_path: str) -> None:
    # Write all markdown files to wiki/
```

**Goal:** By EOD Thursday, wiki/ directory exists, Obsidian-compatible

### Friday: Integration + Testing
```bash
# scripts/test-bootstrap.sh

# Run real bootstrap on FaqZap
time memory-graph bootstrap /path/to/faqzap --mode=retroactive

# Verify output
ls -la wiki/
wc -l wiki/index.md
wc -l wiki/concepts/*.md

# Open in Obsidian
open -a Obsidian wiki/
```

**Goal:** By EOD Friday, Sprint 1 complete. Bootstrap working end-to-end.

---

## Success Criteria (Definition of Done)

All must be true:

- ✅ `ingest_engine.py` working (git + docs + code analysis)
- ✅ `bootstrap_project.py` orchestrates (ingest → compile → store)
- ✅ `wiki_generator.py` creates markdown files
- ✅ Unit tests passing (100%)
- ✅ Integration test: bootstrap FaqZap retroactive (real test)
- ✅ Bootstrap completes in <30 seconds
- ✅ 50-200 memories created per project
- ✅ wiki/ directory Obsidian-compatible (graph view works)
- ✅ index.md < 50 lines
- ✅ concept/*.md < 100 lines each
- ✅ No Phase 1 regressions

---

## How to Start Monday (Week 5)

1. **Create directory structure:**
   ```bash
   cd /Volumes/HDextMacMini/projetos-DEV/claude-improvement/memory-graph
   mkdir -p mcp-server/tests
   ```

2. **Read SPRINT_1_IMPLEMENTATION_PLAN.md** (400 lines, 5 min read)

3. **Start coding `ingest_engine.py`:**
   - Begin with GitAnalyzer class
   - Reference MCP_BOOTSTRAP_SPEC.md for pseudocode

4. **Daily standup** (yourself):
   - What works?
   - What's blocking?
   - Next task?

5. **Friday:** Demo bootstrap on real project, celebrate Sprint 1 done! 🎉

---

## Imports You'll Need

```python
# Standard
import subprocess  # git commands
import json
import os
from pathlib import Path
from typing import List, Dict

# External (add to mcp-server/requirements.txt)
from gitpython import Repo  # or use subprocess
from anthropic import Anthropic  # if calling embedding API
# No heavy deps — keep bootstrap_project() lightweight
```

---

## Reference: Karpathy's Full Idea (For Context)

### The Problem
Most people experience LLMs + documents as RAG: upload docs, LLM retrieves chunks on each query. **No accumulation.** Every question rediscovers knowledge from scratch.

### The Solution
Build a **persistent wiki** that sits between you and raw sources:
1. **Ingest:** New source arrives → LLM reads it, extracts knowledge
2. **Integrate:** Updates existing wiki pages, creates new ones, notes contradictions
3. **Maintain:** Cross-references stay current, synthesis evolves
4. **Query:** Q&A happens against organized wiki, not raw chunks
5. **Feedback:** Answers themselves become new wiki entries (knowledge compounds)

### Why This Works
- **Compound growth:** Each source + each query makes wiki richer
- **Navigation:** Cross-references already there, contradictions flagged
- **Reusability:** Synthesis happens once, queried many times
- **Human + LLM division of labor:** You curate sources + ask questions; LLM does bookkeeping

### Our Adaptation
- **Raw sources** → git history, README, ARCHITECTURE.md, docs/, code comments
- **Compiler** → `bootstrap_project()` tool (extracts + synthesizes)
- **Wiki** → memory.db + wiki/ markdown (Obsidian-friendly)
- **Q&A** → `semantic-search-agent` (existing, reused)
- **Feedback loop** → queries improve wiki (Phase 3)

---

## FAQ (Likely Questions)

**Q: Do I need to change Phase 1 code?**  
A: No. Phase 2 is pure addition. `bootstrap_project()` is new MCP tool. Existing memory-orchestrator, search-agent, audit-validator unchanged.

**Q: What if git history is messy?**  
A: Semantic filtering + confidence scores. Store all with low confidence, let audit-validator filter. Manual review first project, auto-apply thresholds to next projects.

**Q: How do I avoid context window explosion?**  
A: Multi-layer index. Dev never loads all 200 memories at once. Load index.md (2KB), then concept page (2KB), then specific memories if needed. Total query context: ~4KB per question.

**Q: What if bootstrap is slow?**  
A: Profile. Likely culprits: git log parsing, regex on large files, database writes. Optimize in that order.

**Q: When do I start Phase 3?**  
A: Not this sprint. Only after Phase 2 stabilizes for 2+ weeks (5/12 onwards). Phase 3 = live sync, IDE mode, cross-project patterns.

---

## Critical Path (Don't Block On These)

✅ **Must finish by Friday:**
- ingest_engine.py working
- bootstrap_project.py working
- wiki_generator.py working
- Tests passing

⏭️ **Can defer to Sprint 2:**
- Performance optimization (<30s target, but <60s OK for MVP)
- Concept page synthesis (can be simple first iteration)
- Obsidian graph view perfection (works if valid markdown)
- Documentation (examples, tutorials)

---

## What to Tell Claude Code on Monday

When you start new chat, paste this handoff + say:

> "I'm starting Sprint 1 for memory-graph Phase 2. Goal: implement `bootstrap_project()` MCP tool.
>
> [PASTE HANDOFF.md]
>
> Read the handoff above. I want to code ingest_engine.py first (git + docs + code analysis).
> 
> My project structure is `/Volumes/HDextMacMini/projetos-DEV/claude-improvement/memory-graph/`
>
> Reference: MCP_BOOTSTRAP_SPEC.md has pseudocode + API spec. SPRINT_1_IMPLEMENTATION_PLAN.md has my task list.
>
> Let's start: What's the first class I should write?"

---

## Files to Reference While Coding

| File | When | Why |
|---|---|---|
| MCP_BOOTSTRAP_SPEC.md | Before writing any code | Understanding API contract |
| SPRINT_1_IMPLEMENTATION_PLAN.md | Daily | Your task list |
| PHASE_2_ARCHITECTURE_DIAGRAM.md | If stuck on data flow | Understanding how pieces connect |
| docs/ARCHITECTURE.md | If confused about Phase 1 | Context on existing system |

---

## Success Looks Like (Friday EOD)

```bash
$ memory-graph bootstrap /Volumes/HDextMacMini/projetos-DEV/faqzap --mode=retroactive

[Ingest] Analyzing git history... (87 commits analyzed)
[Ingest] Scanning documentation... (5 docs parsed)
[Ingest] Extracting code signals...
[Compile] Deduplicating... (200 → 157 memories)
[Compile] Creating relationships... (143 links)
[Wiki] Generating markdown...

✅ Bootstrap complete in 18.5 seconds
✅ 157 memories created (project: faqzap)
✅ 143 relationships
✅ Wiki ready: /Volumes/HDextMacMini/projetos-DEV/faqzap/wiki/
✅ Obsidian compatible: open wiki/ in Obsidian ✓

Memory breakdown:
  High confidence (0.8+): 98
  Medium (0.5-0.8): 47
  Low (<0.5): 12

Concepts created:
  ✅ concepts/authentication.md (34 memories)
  ✅ concepts/api_design.md (28 memories)
  ✅ concepts/deployment.md (21 memories)
  ✅ concepts/testing.md (18 memories)
  ✅ concepts/tech_stack.md (14 memories)
  ✅ concepts/performance.md (10 memories)

Index: /Volumes/HDextMacMini/projetos-DEV/faqzap/wiki/index.md (42 lines)
```

Then you open Obsidian and see the graph view working. All tests green. **Sprint 1 done.** 🎉

---

**Last Updated:** 2026-04-13  
**Version:** 1.0  
**Next Chat:** Paste this + let's code!
