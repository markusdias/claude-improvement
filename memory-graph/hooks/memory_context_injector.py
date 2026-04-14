#!/usr/bin/env python3
"""
Memory Context Injector — Global hook for UserPromptSubmit

Detects if the current project has been bootstrapped (wiki/ exists) and
automatically injects the most relevant memories as context before the response.

Hook type: UserPromptSubmit
Called by: ~/.claude/settings.json

Reads from: ~/.memorygraph/memories.db (global MemoryGraph database)
Filters by: project_id tag (directory name of git root)
"""

import os
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Project detection
# ---------------------------------------------------------------------------

def get_project_root() -> Optional[Path]:
    """Walk up from cwd until a .git directory is found."""
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        if (parent / '.git').exists():
            return parent
    return None


def is_bootstrapped(project_root: Path) -> bool:
    """Return True if the project has a MemoryGraph wiki."""
    return (project_root / 'wiki' / 'index.md').exists()


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def find_memory_db() -> Optional[Path]:
    """Return the global MemoryGraph database path, or None if it doesn't exist."""
    global_db = Path.home() / '.memorygraph' / 'memories.db'
    if global_db.exists():
        return global_db
    return None


def query_memories(
    memory_db: Path,
    keywords: List[str],
    project_id: str,
    limit: int = 3,
) -> List[Dict]:
    """
    Query the global memory DB for memories matching the keywords,
    scoped to the current project.
    """
    try:
        conn = sqlite3.connect(str(memory_db))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        results = {}

        # Project tag filter ensures we only surface memories for this project
        project_filter = f'%"{project_id}"%'

        for keyword in keywords:
            cursor.execute(
                """
                SELECT id, title, content, type, tags
                FROM memories
                WHERE tags LIKE ?
                  AND (title LIKE ? OR content LIKE ?)
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (project_filter, f'%{keyword}%', f'%{keyword}%', limit),
            )
            for row in cursor.fetchall():
                if row['id'] not in results:
                    results[row['id']] = {
                        'id': row['id'],
                        'title': row['title'],
                        'type': row['type'],
                        'preview': (row['content'] or '')[:200],
                    }

        conn.close()
        return list(results.values())[:limit]

    except Exception:
        # Never disrupt the user experience on DB errors
        return []


# ---------------------------------------------------------------------------
# Keyword extraction
# ---------------------------------------------------------------------------

def extract_keywords(prompt: str, max_keywords: int = 5) -> List[str]:
    """Extract meaningful terms from the user prompt."""
    stopwords = {
        'a', 'an', 'and', 'the', 'is', 'are', 'to', 'of', 'for', 'in',
        'on', 'at', 'with', 'by', 'from', 'as', 'that', 'this', 'it', 'be',
        'fix', 'add', 'implement', 'create', 'make', 'need', 'want', 'can',
        'how', 'why', 'what', 'where', 'when', 'do', 'does', 'did', 'has',
        'have', 'had', 'will', 'would', 'should', 'could', 'let', 'me',
    }

    words = prompt.lower().split()
    keywords = [
        w.strip('.,!?;:()[]{}"\'/\\')
        for w in words
        if w.strip('.,!?;:()[]{}"\'/\\')
        and len(w) > 3
        and w not in stopwords
    ]
    # Preserve order, remove duplicates
    seen = set()
    unique = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            unique.append(kw)

    return unique[:max_keywords]


# ---------------------------------------------------------------------------
# Output formatting
# ---------------------------------------------------------------------------

def format_context(memories: List[Dict]) -> str:
    """Format memories as a compact markdown context block."""
    if not memories:
        return ''

    lines = ['', '<!-- MEMORYGRAPH CONTEXT -->', '**📚 Project context:**', '']
    for i, mem in enumerate(memories, 1):
        lines.append(f"**{i}. {mem['title']}** (`{mem['type']}`)")
        if mem['preview']:
            preview = mem['preview'].replace('\n', ' ')[:150]
            lines.append(f"   {preview}…")
        lines.append('')
    lines.append('<!-- /MEMORYGRAPH CONTEXT -->')
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    prompt = sys.argv[1] if len(sys.argv) > 1 else ''
    if not prompt:
        return

    project_root = get_project_root()
    if not project_root:
        return

    if not is_bootstrapped(project_root):
        return

    memory_db = find_memory_db()
    if not memory_db:
        return

    keywords = extract_keywords(prompt)
    if not keywords:
        return

    project_id = project_root.name
    memories = query_memories(memory_db, keywords, project_id)
    if not memories:
        return

    context = format_context(memories)
    if context:
        print(context)


if __name__ == '__main__':
    main()
