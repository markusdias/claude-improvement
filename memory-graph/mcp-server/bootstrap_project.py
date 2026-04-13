"""
Bootstrap Orchestrator: Ingest → Deduplicate → Relate → Store
Coordinates the entire bootstrap process for a project
"""

import time
import hashlib
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime

from ingest_engine import GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer, Memory
from wiki_generator import WikiGenerator
from utils import save_bootstrap_state


class BootstrapCompiler:
    """Compiles ingested memories: dedup, relate, score"""

    def __init__(self):
        self.memories_cache = {}

    def deduplicate_memories(self, memories: List[Memory]) -> List[Memory]:
        """
        Remove duplicate/similar memories, boost confidence of survivors
        Strategy: semantic similarity > 85% AND same domain → merge
        """
        if not memories:
            return []

        # Sort by confidence (highest first)
        sorted_mems = sorted(memories, key=lambda m: m.confidence, reverse=True)
        unique = []
        merged_from_map = {}

        for mem in sorted_mems:
            # Check if similar to already-seen
            is_duplicate = False

            for existing in unique:
                # Simple similarity check: same source + similar title
                if (mem.source == existing.source and
                    self._are_similar(mem.title, existing.title)):

                    # Boost confidence of survivor
                    existing.confidence = min(1.0, existing.confidence + 0.05)

                    # Track merge
                    if 'merged_from' not in existing.metadata:
                        existing.metadata['merged_from'] = []
                    existing.metadata['merged_from'].append(mem.title)

                    is_duplicate = True
                    break

            if not is_duplicate:
                unique.append(mem)

        return unique

    def _are_similar(self, title1: str, title2: str) -> bool:
        """Simple similarity check (can be enhanced with embeddings)"""
        title1_lower = title1.lower()
        title2_lower = title2.lower()

        # Exact match
        if title1_lower == title2_lower:
            return True

        # Check word overlap (>70%)
        words1 = set(title1_lower.split())
        words2 = set(title2_lower.split())

        if not words1 or not words2:
            return False

        overlap = len(words1 & words2) / max(len(words1), len(words2))
        return overlap > 0.7

    def extract_relationships(self, memories: List[Memory]) -> List[Dict]:
        """
        Create relationships between memories (selective, not exhaustive)
        Types: context, learning, similarity, causal
        Only create meaningful relationships to avoid context explosion
        """
        relationships = []

        for i, mem_a in enumerate(memories):
            # Check against wider range (next 30) to catch more relationships
            for mem_b in memories[i+1:min(i+30, len(memories))]:
                rel_type = self._infer_relationship_type(mem_a, mem_b)

                if rel_type:
                    confidence = self._score_relationship(mem_a, mem_b, rel_type)

                    # Keep moderate-to-high confidence relationships
                    if confidence > 0.55:
                        # Generate stable ID using hash
                        id_a = hashlib.md5(f"{mem_a.source}_{mem_a.title}".encode()).hexdigest()[:8]
                        id_b = hashlib.md5(f"{mem_b.source}_{mem_b.title}".encode()).hexdigest()[:8]

                        relationship = {
                            'source_id': id_a,
                            'target_id': id_b,
                            'relationship_type': rel_type,
                            'confidence': confidence,
                            'description': f"{mem_a.title} → {rel_type} → {mem_b.title}"
                        }
                        relationships.append(relationship)

        return relationships

    def _infer_relationship_type(self, mem_a: Memory, mem_b: Memory) -> Optional[str]:
        """Infer relationship type between two memories (check all types, selective)"""
        tags_overlap = set(mem_a.tags) & set(mem_b.tags)

        # Priority 1: Learning (git → docs mapping)
        if mem_a.source == 'git' and mem_b.source in ['docs', 'readme']:
            if len(tags_overlap) >= 1:
                return 'learning'
        if mem_b.source == 'git' and mem_a.source in ['docs', 'readme']:
            if len(tags_overlap) >= 1:
                return 'learning'

        # Priority 2: Causal (warnings/issues across different sources)
        if (mem_a.type == 'warning' and mem_b.type == 'warning' and
            mem_a.source != mem_b.source):
            return 'causal'

        # Priority 3: Similarity (high word overlap in content)
        if self._are_semantically_similar(mem_a, mem_b):
            return 'similarity'

        # Priority 4: Context (STRICT: only 2+ overlapping domain tags, not 'git')
        # Exclude generic tags like 'git', 'readme', 'documentation'
        domain_tags_a = [t for t in mem_a.tags if t not in ['git', 'readme', 'documentation', 'docs', 'general', 'rules']]
        domain_tags_b = [t for t in mem_b.tags if t not in ['git', 'readme', 'documentation', 'docs', 'general', 'rules']]
        domain_overlap = set(domain_tags_a) & set(domain_tags_b)

        if len(domain_overlap) >= 2:
            return 'context'
        if len(domain_overlap) == 1 and mem_a.type == mem_b.type:  # Same type + 1 domain → context
            return 'context'

        return None

    def _are_semantically_similar(self, mem_a: Memory, mem_b: Memory) -> bool:
        """Check if two memories have similar content (word overlap)"""
        # Skip if both don't have content
        if not mem_a.content or not mem_b.content:
            return False

        # Tokenize and compare
        words_a = set(mem_a.content.lower().split()[:20])  # First 20 words only
        words_b = set(mem_b.content.lower().split()[:20])

        if not words_a or not words_b:
            return False

        overlap = len(words_a & words_b) / max(len(words_a), len(words_b))
        return overlap > 0.4  # >40% word overlap

    def _score_relationship(self, mem_a: Memory, mem_b: Memory, rel_type: str) -> float:
        """Score strength of relationship based on type"""
        score = 0.55  # Base score for selected relationships

        tags_overlap = len(set(mem_a.tags) & set(mem_b.tags))

        # Context relationships: score from tag overlap
        if rel_type == 'context':
            score += min(0.25, tags_overlap * 0.1)

        # Learning relationships: score from both high confidence
        elif rel_type == 'learning':
            score += 0.15
            if mem_a.confidence > 0.7 and mem_b.confidence > 0.7:
                score += 0.1

        # Similarity relationships: high if both are high confidence
        elif rel_type == 'similarity':
            score += 0.1
            if mem_a.confidence > 0.7 and mem_b.confidence > 0.7:
                score += 0.15

        # Boost if both memories are high confidence
        if mem_a.confidence > 0.8 and mem_b.confidence > 0.8:
            score += 0.05

        return min(score, 1.0)


def _inject_wiki_pointer(project_path: Path, domains: Dict[str, int], wiki_generated: bool) -> None:
    """
    Inject wiki usage instructions into CLAUDE.md of target project.
    Creates file if it doesn't exist, updates existing Knowledge Base section.

    Args:
        project_path: Path to target project root
        domains: Dict of detected domains {domain: count}
        wiki_generated: Whether wiki was actually generated
    """
    if not wiki_generated or not domains:
        return

    claude_md_path = project_path / 'CLAUDE.md'

    # Build Knowledge Base block
    domains_list = ', '.join(sorted(domains.keys()))
    wiki_block = f"""## Knowledge Base (wiki/)
<!-- MEMORYGRAPH:START — não edite manualmente, atualizado pelo bootstrap -->
Este projeto tem contexto semântico gerado automaticamente em `wiki/`.

Antes de qualquer tarefa significativa:
1. `wiki/warnings/issues.md` — bugs críticos conhecidos (ler sempre)
2. `wiki/index.md` — mapa de domínios
3. Domínios disponíveis: {domains_list}

Use `mcp__memorygraph__contextual_search` com palavras-chave da tarefa para contexto adicional.
Última atualização: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
<!-- MEMORYGRAPH:END -->"""

    try:
        # If CLAUDE.md doesn't exist, create it
        if not claude_md_path.exists():
            content = f"# Instruções do Projeto\n\n{wiki_block}\n"
            claude_md_path.write_text(content, encoding='utf-8')
            print(f"  ✓ Created CLAUDE.md with wiki pointer")
            return

        # If exists, update or insert Knowledge Base section
        existing = claude_md_path.read_text(encoding='utf-8')

        # Check if section already exists
        if '<!-- MEMORYGRAPH:START' in existing:
            # Replace existing block
            start = existing.find('<!-- MEMORYGRAPH:START')
            end = existing.find('<!-- MEMORYGRAPH:END -->') + len('<!-- MEMORYGRAPH:END -->')
            if start != -1 and end > start:
                updated = existing[:start] + wiki_block + existing[end:]
                claude_md_path.write_text(updated, encoding='utf-8')
                print(f"  ✓ Updated Knowledge Base section in CLAUDE.md")
            return
        else:
            # Append new section
            if not existing.endswith('\n'):
                existing += '\n'
            updated = existing + '\n' + wiki_block + '\n'
            claude_md_path.write_text(updated, encoding='utf-8')
            print(f"  ✓ Added Knowledge Base section to CLAUDE.md")

    except Exception as e:
        print(f"  ⚠️  Failed to inject wiki pointer into CLAUDE.md: {e}")


def bootstrap_project(
    project_path: str,
    mode: str = "new",
    depth_months: Optional[int] = None,
    project_id: Optional[str] = None,
    max_memories: int = 200,
    confidence_threshold: float = 0.3,
    save_wiki: bool = False,
) -> Dict:
    """
    Main bootstrap orchestrator

    Args:
        project_path: Absolute path to project root
        mode: 'new' (3 months) or 'retroactive' (12+ months)
        depth_months: Override depth (optional)
        project_id: Project namespace ID (extracted from dirname if not provided)
        max_memories: Cap output (default 200)
        confidence_threshold: Filter by confidence (default 0.3, store all)
        save_wiki: Generate markdown files (Phase 2, part 2)

    Returns:
        Dict with bootstrap results (memories_created, relationships, duration, etc)
    """

    start_time = time.time()

    # Validate project path
    project_path = Path(project_path)
    if not project_path.exists():
        return {
            'status': 'error',
            'error_code': 'PROJECT_NOT_FOUND',
            'message': f'Project path does not exist: {project_path}'
        }

    if not (project_path / '.git').exists():
        return {
            'status': 'error',
            'error_code': 'NOT_A_GIT_REPO',
            'message': f'Project path is not a git repository: {project_path}'
        }

    # Extract project_id from dirname
    if not project_id:
        project_id = project_path.name

    # Determine depth
    if depth_months is None:
        depth_months = 12 if mode == 'retroactive' else 3

    print(f"[Bootstrap] Starting {mode} bootstrap of {project_id}")
    print(f"[Ingest] Analyzing git history (last {depth_months} months)...")

    # Phase 1: Ingest (parallel-like)
    compiler = BootstrapCompiler()

    git_analyzer = GitAnalyzer(str(project_path), depth_months=depth_months)
    git_memories = git_analyzer.analyze()
    print(f"  ✓ Git: {len(git_memories)} memories extracted")

    docs_analyzer = DocsAnalyzer(str(project_path))
    docs_memories = docs_analyzer.analyze()
    print(f"  ✓ Docs: {len(docs_memories)} memories extracted")

    code_analyzer = CodeSignalAnalyzer(str(project_path))
    code_memories = code_analyzer.analyze()
    print(f"  ✓ Code: {len(code_memories)} memories extracted")

    all_memories = git_memories + docs_memories + code_memories

    # Phase 2: Compile
    print(f"[Compile] Processing {len(all_memories)} raw memories...")

    # Deduplicate
    unique_memories = compiler.deduplicate_memories(all_memories)
    print(f"  ✓ Deduplicated: {len(all_memories)} → {len(unique_memories)} memories")

    # Filter by confidence threshold
    filtered_memories = [
        m for m in unique_memories
        if m.confidence >= confidence_threshold
    ]
    print(f"  ✓ Filtered by confidence: {len(unique_memories)} → {len(filtered_memories)}")

    # Cap to max_memories
    if len(filtered_memories) > max_memories:
        # Keep highest confidence memories
        final_memories = sorted(
            filtered_memories,
            key=lambda m: m.confidence,
            reverse=True
        )[:max_memories]
        print(f"  ⚠️  Capped to {max_memories} (removed {len(filtered_memories) - max_memories} low-confidence)")
    else:
        final_memories = filtered_memories

    # Create relationships
    print(f"[Compile] Creating relationships...")
    relationships = compiler.extract_relationships(final_memories)
    print(f"  ✓ Relationships: {len(relationships)} created")

    # Prepare output
    duration = time.time() - start_time

    # Analyze memories by type/confidence
    memory_by_type = {}
    memory_by_confidence = {'high': 0, 'medium': 0, 'low': 0}

    for mem in final_memories:
        memory_by_type[mem.type] = memory_by_type.get(mem.type, 0) + 1

        if mem.confidence >= 0.8:
            memory_by_confidence['high'] += 1
        elif mem.confidence >= 0.5:
            memory_by_confidence['medium'] += 1
        else:
            memory_by_confidence['low'] += 1

    # Count by domain
    domain_counts = {}
    for mem in final_memories:
        for tag in mem.tags:
            if tag not in ['git', 'readme', 'documentation']:
                domain_counts[tag] = domain_counts.get(tag, 0) + 1

    # Generate wiki if requested
    wiki_path = str(project_path / 'wiki')
    wiki_generated = False
    if save_wiki:
        try:
            print(f"[Wiki] Generating markdown files...")
            wiki_generator = WikiGenerator(project_id, wiki_path)
            wiki_files = wiki_generator.generate(final_memories, relationships, {
                'duration_seconds': round(duration, 1),
                'timestamp': datetime.now().isoformat()
            })
            wiki_generator.save_to_disk(wiki_files)
            wiki_generated = True
            print(f"  ✓ Wiki generated: {len(wiki_files)} files written to {wiki_path}")
        except Exception as e:
            print(f"⚠️  Wiki generation failed: {e}")

    result = {
        'status': 'success',
        'project_id': project_id,
        'project_path': str(project_path),
        'duration_seconds': round(duration, 1),
        'timestamp': datetime.now().isoformat(),

        'memories_summary': {
            'total': len(final_memories),
            'by_type': memory_by_type,
            'by_confidence': memory_by_confidence,
            'by_domain': domain_counts,
        },

        'relationships_summary': {
            'total': len(relationships),
            'by_type': _count_relationships_by_type(relationships),
        },

        'sources_analyzed': {
            'git': {'memories': len(git_memories)},
            'docs': {'memories': len(docs_memories)},
            'code': {'memories': len(code_memories)},
        },

        'memory_quality': {
            'ingest_coverage': f"{len(git_memories)} git, {len(docs_memories)} docs, {len(code_memories)} code",
            'dedup_ratio': round(
                (len(all_memories) - len(unique_memories)) / len(all_memories) * 100,
                1
            ) if all_memories else 0,
        },

        'wiki_output': {
            'path': wiki_path if save_wiki else None,
            'generated': wiki_generated,
        }
    }

    # Import memories into memorygraph MCP (memory.db) for Claude Code queries
    mcp_result = import_to_memorygraph(final_memories, relationships, project_id)

    # Inject wiki pointer into CLAUDE.md (Gap 1)
    _inject_wiki_pointer(project_path, domain_counts, wiki_generated)

    # Save bootstrap state for incremental sync
    try:
        # Get the latest commit hash from git memories
        latest_commit_hash = None
        for git_mem in git_memories:
            if 'hash' in git_mem.metadata:
                latest_commit_hash = git_mem.metadata['hash']
                break

        if latest_commit_hash:
            state = {
                'project_id': project_id,
                'last_bootstrap_timestamp': datetime.now().isoformat(),
                'last_commit_hash': latest_commit_hash,
                'memories_count': len(final_memories),
                'bootstrap_mode': mode,
                'last_analyzed_sources': ['git', 'docs', 'config']
            }
            save_bootstrap_state(str(project_path), state)
    except Exception as e:
        print(f"⚠️  Failed to save bootstrap state: {e}")

    print(f"\n✅ Bootstrap complete in {duration:.1f}s")
    print(f"✅ {len(final_memories)} memories created")
    print(f"✅ {len(relationships)} relationships")
    if wiki_generated:
        print(f"✅ Wiki generated at {wiki_path}")

    return result


def import_to_memorygraph(memories: List[Memory], relationships: List[Dict], project_id: str) -> Dict:
    """
    Import compiled memories into memorygraph MCP (memory.db) via CLI.
    Enables Claude Code to query project context via recall_memories().

    Args:
        memories: List of compiled Memory objects
        relationships: List of relationship dicts
        project_id: Project namespace tag

    Returns:
        {'imported': int, 'skipped': int, 'error': str|None}
    """
    import json
    import subprocess
    import tempfile

    export_payload = {
        "format_version": "1.0",
        "memories": [],
        "relationships": []
    }

    # Map our types to memorygraph MemoryType enum values
    type_map = {
        'decision': 'workflow',
        'pattern': 'code_pattern',
        'warning': 'problem',
        'invariant': 'code_pattern',  # Prescriptive rules stored as patterns
        'context': 'general',
        'learning': 'solution',
        'technology': 'technology',
    }

    # Convert Memory objects to memorygraph JSON format
    for mem in memories:
        export_payload["memories"].append({
            "id": f"{project_id}_{__import__('hashlib').md5(f'{mem.source}:{mem.title}'.encode()).hexdigest()[:12]}",
            "type": type_map.get(mem.type, 'general'),
            "title": mem.title[:120],
            "content": mem.content[:1000],
            "tags": mem.tags + [project_id],
            "metadata": {
                **(mem.metadata or {}),
                "project": project_id,
                "bootstrapped": True,
            }
        })

    # Convert relationships
    seen_pairs = set()
    for rel in relationships:
        src_id = f"{project_id}_{rel.get('source_id', '')}"
        tgt_id = f"{project_id}_{rel.get('target_id', '')}"
        pair = (src_id, tgt_id)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        export_payload["relationships"].append({
            "source_id": src_id,
            "target_id": tgt_id,
            "relationship_type": rel.get("relationship_type", "context"),
            "description": rel.get("description", "")[:200]
        })

    # Write to temp file and import
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(export_payload, f)
            tmp_path = f.name

        result = subprocess.run(
            ['memorygraph', 'import', '--format', 'json', '--input', tmp_path, '--skip-duplicates'],
            capture_output=True, text=True, timeout=30
        )

        if result.returncode == 0:
            imported = len(export_payload["memories"])
            print(f"  ✓ MCP: {imported} memories imported to memory.db")
            return {'imported': imported, 'skipped': 0, 'error': None}
        else:
            err = result.stderr[-200:] if result.stderr else "unknown error"
            print(f"  ⚠️  MCP import failed: {err}")
            return {'imported': 0, 'skipped': 0, 'error': err}

    except Exception as e:
        print(f"  ⚠️  MCP import error: {e}")
        return {'imported': 0, 'skipped': 0, 'error': str(e)}
    finally:
        import os
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def _count_relationships_by_type(relationships: List[Dict]) -> Dict[str, int]:
    """Count relationships by type"""
    counts = {}
    for rel in relationships:
        rel_type = rel['relationship_type']
        counts[rel_type] = counts.get(rel_type, 0) + 1
    return counts


def _detect_stale_invariants(new_memories: List[Memory], existing_invariants: List[Memory]) -> None:
    """
    Detect if new commits modify areas covered by existing invariant rules.
    If so, mark the invariant as potentially_stale.

    Args:
        new_memories: Newly ingested memories from sync
        existing_invariants: Invariants from previous bootstrap (to be updated)
    """
    if not new_memories or not existing_invariants:
        return

    # Extract domains from new memories
    new_domains = set()
    for mem in new_memories:
        for tag in mem.tags:
            if tag not in ['git', 'readme', 'documentation', 'general', 'docs']:
                new_domains.add(tag)
                break

    # Mark invariants in touched domains as potentially stale
    for invariant in existing_invariants:
        for tag in invariant.tags:
            if tag in new_domains:
                invariant.metadata['potentially_stale'] = True
                break


def sync_project(
    project_path: str,
    force_full_bootstrap: bool = False,
    max_new_memories: int = 50,
    save_wiki: bool = True,
) -> Dict:
    """
    Incremental wiki sync — detect new commits, ingest only those, merge with existing.

    If .memory-graph-state.json doesn't exist, falls back to full bootstrap.
    Otherwise, detects only commits since last_commit_hash and ingests those.

    Args:
        project_path: project root
        force_full_bootstrap: if True, ignores state and runs full bootstrap
        max_new_memories: limit new memories in a single sync (safety cap)
        save_wiki: if True, regenerate wiki files on disk

    Returns:
        {
            'status': 'synced' | 'bootstrapped' | 'no_changes' | 'error',
            'new_memories': [...],
            'updated_concepts': [...],
            'new_relationships': [...],
            'timestamp': datetime.isoformat(),
            'duration_seconds': float,
        }
    """
    from utils import load_bootstrap_state, save_bootstrap_state, get_commit_range_since

    start_time = datetime.now()
    project_path = Path(project_path)
    project_id = project_path.name

    try:
        # 1. Check if state exists
        state = load_bootstrap_state(project_path)

        if state is None or force_full_bootstrap:
            # No state found, run full bootstrap
            result = bootstrap_project(
                str(project_path),
                mode='retroactive',
                project_id=project_id,
                save_wiki=save_wiki
            )
            return {**result, 'status': 'bootstrapped'}

        # 2. Get new commits since last bootstrap
        last_commit_hash = state.get('last_commit_hash')
        if not last_commit_hash:
            # State corrupt, fall back to bootstrap
            result = bootstrap_project(str(project_path), mode='retroactive', project_id=project_id, save_wiki=save_wiki)
            return {**result, 'status': 'bootstrapped'}

        new_commit_hashes = get_commit_range_since(str(project_path), last_commit_hash)

        if not new_commit_hashes:
            # No new commits
            duration = (datetime.now() - start_time).total_seconds()
            return {
                'status': 'no_changes',
                'new_memories': [],
                'updated_concepts': [],
                'new_relationships': [],
                'timestamp': datetime.now().isoformat(),
                'duration_seconds': round(duration, 1),
            }

        # 3. Ingest only new commits
        print(f"[Sync] Detected {len(new_commit_hashes)} new commits since {last_commit_hash[:8]}")
        git_analyzer = GitAnalyzer(
            str(project_path),
            depth_months=None,
            since_commit=f"{last_commit_hash}..HEAD"
        )
        new_git_memories = git_analyzer.analyze()
        new_git_memories = new_git_memories[:max_new_memories]  # Cap

        print(f"[Sync] Extracted {len(new_git_memories)} memories from new commits")

        if not new_git_memories:
            # No memories found in new commits
            duration = (datetime.now() - start_time).total_seconds()
            return {
                'status': 'no_changes',
                'new_memories': [],
                'updated_concepts': [],
                'new_relationships': [],
                'timestamp': datetime.now().isoformat(),
                'duration_seconds': round(duration, 1),
            }

        # 4. Deduplicate (new against themselves, assume existing already deduped)
        compiler = BootstrapCompiler()
        deduplicated_new = compiler.deduplicate_memories(new_git_memories)

        # 5. Extract relationships for new memories
        relationships = compiler.extract_relationships(deduplicated_new)

        # 6. Update wiki incrementally
        updated_concepts = []
        if save_wiki:
            try:
                print(f"[Wiki] Updating concept pages for new memories...")
                wiki_path = str(project_path / 'wiki')
                wiki_generator = WikiGenerator(project_id, wiki_path)
                # Generate only concept pages affected by new memories
                updated_concepts = wiki_generator.generate_incremental(deduplicated_new)
                print(f"  ✓ Updated {len(updated_concepts)} concept pages")
            except Exception as e:
                print(f"⚠️  Wiki update failed: {e}")

        # 7. Update state
        latest_hash = new_commit_hashes[0] if new_commit_hashes else last_commit_hash
        new_state = state.copy()
        new_state['last_bootstrap_timestamp'] = datetime.now().isoformat()
        new_state['last_commit_hash'] = latest_hash
        new_state['last_sync_timestamp'] = datetime.now().isoformat()
        new_state['memories_count'] = state.get('memories_count', 0) + len(deduplicated_new)
        save_bootstrap_state(str(project_path), new_state)

        # 8. Import new memories to memorygraph MCP (Sprint 3 pendency fix)
        mcp_result = import_to_memorygraph(deduplicated_new, relationships, project_id)

        duration = (datetime.now() - start_time).total_seconds()

        print(f"\n✅ Sync complete in {duration:.1f}s")
        print(f"✅ {len(deduplicated_new)} new memories ingested")
        print(f"✅ {len(relationships)} new relationships")
        print(f"✅ MCP: {mcp_result.get('imported', 0)} memories imported to memory.db")

        return {
            'status': 'synced',
            'new_memories': deduplicated_new,
            'updated_concepts': updated_concepts,
            'new_relationships': relationships,
            'mcp_result': mcp_result,
            'timestamp': datetime.now().isoformat(),
            'duration_seconds': round(duration, 1),
        }

    except Exception as e:
        print(f"❌ Sync failed: {e}")
        duration = (datetime.now() - start_time).total_seconds()
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat(),
            'duration_seconds': round(duration, 1),
        }
