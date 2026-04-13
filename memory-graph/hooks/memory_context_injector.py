#!/usr/bin/env python3
"""
Memory Context Injector — Global hook for UserPromptSubmit

Detects if the current project has a bootstrap wiki and automatically
injects relevant memories as context before the response.

Called by: ~/.claude/settings.json hook UserPromptSubmit
"""

import os
import sqlite3
import sys
from pathlib import Path
from typing import List, Dict, Optional


def get_project_root() -> Optional[Path]:
    """Detect current project root (has .git directory)"""
    cwd = Path.cwd()
    for parent in [cwd] + list(cwd.parents):
        if (parent / '.git').exists():
            return parent
    return None


def find_memory_db(project_root: Path) -> Optional[Path]:
    """Find memory.db in project wiki directory"""
    wiki_dir = project_root / 'wiki'
    if not wiki_dir.exists():
        return None

    # Try standard location
    memory_db = wiki_dir / 'memory.db'
    if memory_db.exists():
        return memory_db

    # Try checking for MCP default path (fallback)
    # This would be project-specific based on MCP configuration
    return None


def extract_keywords(prompt: str, max_keywords: int = 5) -> List[str]:
    """Extract key terms from user prompt (simple tokenization)"""
    # Remove common words
    stopwords = {
        'a', 'an', 'and', 'the', 'is', 'are', 'to', 'of', 'for', 'in',
        'on', 'at', 'with', 'by', 'from', 'as', 'that', 'this', 'it',
        'fix', 'add', 'implement', 'create', 'make', 'need', 'want',
    }

    # Split and clean
    words = prompt.lower().split()
    keywords = [
        w.strip('.,!?;:') for w in words
        if w.strip('.,!?;:') and len(w) > 3 and w not in stopwords
    ]

    return list(dict.fromkeys(keywords))[:max_keywords]  # Remove duplicates, limit


def query_memories(memory_db: Path, keywords: List[str], limit: int = 3) -> List[Dict]:
    """Query memory.db for relevant memories"""
    try:
        conn = sqlite3.connect(str(memory_db))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        memories = []

        # For each keyword, find matching memories (simple substring match)
        for keyword in keywords:
            cursor.execute(
                """
                SELECT id, title, content, type, tags FROM memories
                WHERE title LIKE ? OR content LIKE ?
                LIMIT ?
                """,
                (f"%{keyword}%", f"%{keyword}%", limit)
            )
            for row in cursor.fetchall():
                memories.append({
                    'id': row['id'],
                    'title': row['title'],
                    'type': row['type'],
                    'tags': row['tags'],
                    'preview': row['content'][:200] if row['content'] else '',
                })

        conn.close()

        # Deduplicate by ID
        unique = {}
        for mem in memories:
            if mem['id'] not in unique:
                unique[mem['id']] = mem

        return list(unique.values())[:limit]

    except Exception as e:
        # Silently fail — don't disrupt user experience on DB errors
        return []


def format_memory_context(memories: List[Dict]) -> str:
    """Format memories as markdown context block"""
    if not memories:
        return ""

    lines = []
    lines.append("\n<!-- MEMORYGRAPH CONTEXT INJECTED -->")
    lines.append("**📚 Context from project wiki:**\n")

    for i, mem in enumerate(memories, 1):
        lines.append(f"**{i}. {mem['title']}** (`{mem['type']}`)")
        if mem['preview']:
            lines.append(f"   {mem['preview'][:150]}...")
        lines.append("")

    lines.append("<!-- END MEMORYGRAPH CONTEXT -->")
    return '\n'.join(lines)


def main():
    """Main hook entry point"""
    # Get arguments from Claude Code hook system
    prompt = sys.argv[1] if len(sys.argv) > 1 else ""

    if not prompt:
        return

    # 1. Detect project
    project_root = get_project_root()
    if not project_root:
        return

    # 2. Check if project is bootstrapped
    wiki_index = project_root / 'wiki' / 'index.md'
    if not wiki_index.exists():
        return

    # 3. Find memory.db
    memory_db = find_memory_db(project_root)
    if not memory_db or not memory_db.exists():
        return

    # 4. Extract keywords
    keywords = extract_keywords(prompt)
    if not keywords:
        return

    # 5. Query memories
    memories = query_memories(memory_db, keywords)
    if not memories:
        return

    # 6. Format and inject context
    context = format_memory_context(memories)
    if context:
        # Write context to stdout for Claude Code to prepend
        print(context)


if __name__ == '__main__':
    main()
