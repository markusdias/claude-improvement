"""
Utility functions for bootstrap: scoring, dedup helpers, confidence calculation
"""

from typing import List, Dict, Tuple, Optional
import hashlib


def score_memory_confidence(
    source: str,
    memory_type: str,
    domain_count: int,
    has_detail: bool = False
) -> float:
    """
    Score confidence of a memory based on multiple factors

    Args:
        source: Where it came from (git, docs, config, code)
        memory_type: Type of memory (decision, pattern, warning, etc)
        domain_count: How many domains are tagged
        has_detail: If the content has substantial detail

    Returns:
        Confidence score 0.0-1.0
    """
    confidence = 0.5  # baseline

    # Source reliability
    source_scores = {
        'git': 0.15,
        'docs': 0.2,
        'config': 0.2,
        'code_comment': 0.1,
    }
    confidence += source_scores.get(source, 0.1)

    # Memory type reliability
    type_scores = {
        'decision': 0.15,
        'pattern': 0.1,
        'context': 0.05,
        'warning': 0.1,
        'technology': 0.15,
        'learning': 0.1,
    }
    confidence += type_scores.get(memory_type, 0.05)

    # Domain clarity boost
    if domain_count >= 2:
        confidence += 0.1
    elif domain_count == 1:
        confidence += 0.05

    # Detail boost
    if has_detail:
        confidence += 0.05

    return min(confidence, 1.0)


def calculate_text_similarity(text1: str, text2: str) -> float:
    """
    Calculate similarity between two texts (0.0-1.0)
    Uses simple word overlap (can be enhanced with embeddings)
    """
    if not text1 or not text2:
        return 0.0

    words1 = set(text1.lower().split())
    words2 = set(text2.lower().split())

    if not words1 or not words2:
        return 0.0

    intersection = len(words1 & words2)
    union = len(words1 | words2)

    return intersection / union if union > 0 else 0.0


def hash_memory_id(source: str, title: str) -> str:
    """
    Generate a unique ID for a memory
    Useful for deduplication and relationships
    """
    combined = f"{source}:{title}"
    return hashlib.md5(combined.encode()).hexdigest()[:12]


def group_memories_by_domain(memories: List) -> Dict[str, List]:
    """Group a list of Memory objects by their primary domain tag"""
    from collections import defaultdict

    groups = defaultdict(list)

    for memory in memories:
        # Use first significant tag
        domain = None
        for tag in memory.tags:
            if tag not in ['git', 'docs', 'documentation', 'general']:
                domain = tag
                break

        if domain is None:
            domain = memory.tags[0] if memory.tags else 'general'

        groups[domain].append(memory)

    return dict(groups)


def extract_domains_from_text(text: str) -> List[str]:
    """
    Extract likely domain keywords from text
    Useful for auto-tagging
    """
    domain_keywords = {
        'auth': ['auth', 'session', 'jwt', 'oauth', 'login', 'password', 'security'],
        'api': ['api', 'endpoint', 'route', 'http', 'rest', 'graphql'],
        'database': ['db', 'database', 'sql', 'postgres', 'mongo', 'redis', 'cache'],
        'testing': ['test', 'unit', 'integration', 'e2e', 'jest', 'pytest'],
        'performance': ['perf', 'optimize', 'cache', 'latency', 'throughput', 'memory'],
        'ui': ['ui', 'component', 'frontend', 'react', 'vue', 'angular', 'button'],
        'deploy': ['deploy', 'docker', 'kubernetes', 'infrastructure', 'ci', 'cd'],
        'monitoring': ['monitor', 'alert', 'log', 'observability', 'trace'],
    }

    text_lower = text.lower()
    found_domains = set()

    for domain, keywords in domain_keywords.items():
        for keyword in keywords:
            if keyword in text_lower:
                found_domains.add(domain)
                break

    return list(found_domains) if found_domains else []


def format_memory_for_display(memory) -> str:
    """Format a Memory object for readable display"""
    lines = []
    lines.append(f"Title: {memory.title}")
    lines.append(f"Type: {memory.type}")
    lines.append(f"Confidence: {memory.confidence:.2f}")
    lines.append(f"Tags: {', '.join(memory.tags)}")
    lines.append(f"Source: {memory.source}")
    lines.append(f"Content: {memory.content[:100]}...")

    return '\n'.join(lines)


# State management for incremental sync

def load_bootstrap_state(project_path) -> Optional[Dict]:
    """
    Load bootstrap state from .memory-graph-state.json
    Returns None if state doesn't exist (first bootstrap)
    """
    import json
    from pathlib import Path

    state_file = Path(project_path) / '.memory-graph-state.json'
    if not state_file.exists():
        return None

    try:
        with open(state_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Failed to load state: {e}")
        return None


def save_bootstrap_state(project_path: str, state: Dict) -> None:
    """
    Persist bootstrap state to .memory-graph-state.json
    Useful for incremental sync to know when last bootstrap happened
    """
    import json
    from pathlib import Path

    state_file = Path(project_path) / '.memory-graph-state.json'
    try:
        with open(state_file, 'w') as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"Warning: Failed to save state: {e}")


def get_commit_range_since(project_path: str, since_commit_hash: str) -> List[str]:
    """
    Get list of commit hashes since a given commit
    Used in sync mode: get new commits since last bootstrap

    Args:
        project_path: path to git repo
        since_commit_hash: commit hash to start from (exclusive)

    Returns:
        List of commit hashes (newest first)
    """
    import subprocess
    from pathlib import Path

    project_path = Path(project_path)

    # Use range syntax: since_hash..HEAD includes all commits after since_hash
    try:
        result = subprocess.run(
            ['git', 'log', f'{since_commit_hash}..HEAD', '--format=%H'],
            cwd=project_path,
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            # Handle rebased/deleted commit gracefully
            return []

        hashes = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
        return hashes  # git log returns newest first by default

    except Exception as e:
        print(f"Warning: Failed to get commit range: {e}")
        return []
