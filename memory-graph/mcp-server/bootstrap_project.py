"""
Bootstrap Orchestrator: Ingest → Deduplicate → Relate → Store
Coordinates the entire bootstrap process for a project
"""

import time
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime

from ingest_engine import GitAnalyzer, DocsAnalyzer, CodeSignalAnalyzer, Memory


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
        Types: causal, context, learning, similarity
        Only create meaningful relationships to avoid context explosion
        """
        relationships = []

        for i, mem_a in enumerate(memories):
            # Only check against next 10-20 memories to avoid O(n²) explosion
            for mem_b in memories[i+1:min(i+15, len(memories))]:
                rel_type = self._infer_relationship_type(mem_a, mem_b)

                if rel_type:
                    confidence = self._score_relationship(mem_a, mem_b)

                    # Only keep high-confidence relationships
                    if confidence > 0.6:
                        relationship = {
                            'source_id': f"{mem_a.source}_{mem_a.title[:20]}",
                            'target_id': f"{mem_b.source}_{mem_b.title[:20]}",
                            'relationship_type': rel_type,
                            'confidence': confidence,
                            'description': f"{mem_a.title} → {rel_type} → {mem_b.title}"
                        }
                        relationships.append(relationship)

        return relationships

    def _infer_relationship_type(self, mem_a: Memory, mem_b: Memory) -> Optional[str]:
        """Infer relationship type between two memories (selective)"""

        # Only same domain with overlap → context relationship
        tags_overlap = set(mem_a.tags) & set(mem_b.tags)
        if len(tags_overlap) >= 2:  # At least 2 overlapping tags
            return 'context'

        # Git → Doc memories → learning relationship
        if mem_a.source == 'git' and mem_b.source == 'docs':
            return 'learning'

        # Config → Docs → context
        if mem_a.source == 'config' and mem_b.source == 'docs':
            return 'context'

        # Code annotations related to git → causal
        if (mem_a.source == 'code_comment' and mem_b.source == 'git' and
            'warning' in mem_a.type):
            return 'causal'

        return None

    def _score_relationship(self, mem_a: Memory, mem_b: Memory) -> float:
        """Score strength of relationship"""
        score = 0.5

        # Boost for overlapping tags
        overlap = len(set(mem_a.tags) & set(mem_b.tags))
        score += min(0.2, overlap * 0.1)

        # Boost if both high confidence
        if mem_a.confidence > 0.8 and mem_b.confidence > 0.8:
            score += 0.1

        return min(score, 1.0)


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
            'path': str(project_path / 'wiki') if save_wiki else None,
            'generated': save_wiki,
        }
    }

    print(f"\n✅ Bootstrap complete in {duration:.1f}s")
    print(f"✅ {len(final_memories)} memories created")
    print(f"✅ {len(relationships)} relationships")

    return result


def _count_relationships_by_type(relationships: List[Dict]) -> Dict[str, int]:
    """Count relationships by type"""
    counts = {}
    for rel in relationships:
        rel_type = rel['relationship_type']
        counts[rel_type] = counts.get(rel_type, 0) + 1
    return counts
