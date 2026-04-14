"""
SQLite storage layer for MemoryGraph.
Shared between CLI subcommands and the MCP server.

Database location: ~/.memorygraph/memories.db
"""

import json
import hashlib
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

DB_DIR = Path.home() / '.memorygraph'
DB_PATH = DB_DIR / 'memories.db'


# ---------------------------------------------------------------------------
# Connection & schema
# ---------------------------------------------------------------------------

def get_connection() -> sqlite3.Connection:
    DB_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS memories (
            id          TEXT PRIMARY KEY,
            type        TEXT NOT NULL DEFAULT 'general',
            title       TEXT NOT NULL,
            content     TEXT DEFAULT '',
            tags        TEXT DEFAULT '[]',
            metadata    TEXT DEFAULT '{}',
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS relationships (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id           TEXT NOT NULL,
            target_id           TEXT NOT NULL,
            relationship_type   TEXT NOT NULL DEFAULT 'context',
            description         TEXT DEFAULT '',
            created_at          TEXT DEFAULT (datetime('now')),
            UNIQUE(source_id, target_id, relationship_type)
        );

        CREATE INDEX IF NOT EXISTS idx_memories_type    ON memories(type);
        CREATE INDEX IF NOT EXISTS idx_memories_updated ON memories(updated_at);
        CREATE INDEX IF NOT EXISTS idx_rels_source      ON relationships(source_id);
        CREATE INDEX IF NOT EXISTS idx_rels_target      ON relationships(target_id);
    """)
    conn.commit()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _generate_id(type: str, title: str, project_id: str = '') -> str:
    raw = f"{project_id}:{type}:{title}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def _row_to_dict(row) -> Optional[Dict]:
    if row is None:
        return None
    d = dict(row)
    for field in ('tags', 'metadata'):
        if field in d and d[field]:
            try:
                d[field] = json.loads(d[field])
            except (json.JSONDecodeError, TypeError):
                d[field] = [] if field == 'tags' else {}
    return d


# ---------------------------------------------------------------------------
# Write operations
# ---------------------------------------------------------------------------

def store_memory(
    type: str,
    title: str,
    content: str = '',
    tags: List[str] = None,
    metadata: Dict = None,
    id: str = None,
    skip_if_exists: bool = False,
) -> Dict:
    """Store or replace a memory. Returns {id, created: bool}."""
    tags = tags or []
    metadata = metadata or {}

    if not id:
        project_id = metadata.get('project', '')
        id = _generate_id(type, title, project_id)

    conn = get_connection()
    try:
        if skip_if_exists:
            existing = conn.execute("SELECT id FROM memories WHERE id = ?", (id,)).fetchone()
            if existing:
                return {'id': id, 'created': False}

        conn.execute(
            """
            INSERT OR REPLACE INTO memories (id, type, title, content, tags, metadata, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (id, type, title[:120], content[:2000], json.dumps(tags), json.dumps(metadata)),
        )
        conn.commit()
        return {'id': id, 'created': True}
    finally:
        conn.close()


def update_memory(
    id: str,
    content: str = None,
    tags: List[str] = None,
    metadata: Dict = None,
) -> Dict:
    """Update an existing memory's fields."""
    existing = get_memory(id)
    if not existing:
        return {'error': f'Memory {id} not found'}
    return store_memory(
        type=existing['type'],
        title=existing['title'],
        content=content if content is not None else existing.get('content', ''),
        tags=tags if tags is not None else existing.get('tags', []),
        metadata={**existing.get('metadata', {}), **(metadata or {})},
        id=id,
        skip_if_exists=False,
    )


def create_relationship(
    source_id: str,
    target_id: str,
    relationship_type: str,
    description: str = '',
) -> bool:
    """Create a directed relationship between two memories."""
    if not source_id or not target_id:
        return False
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO relationships (source_id, target_id, relationship_type, description)
            VALUES (?, ?, ?, ?)
            """,
            (source_id, target_id, relationship_type, description[:200]),
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()


def import_batch(
    memories: List[Dict],
    relationships: List[Dict],
    skip_duplicates: bool = True,
) -> Dict:
    """Batch-import memories and relationships. Returns import statistics."""
    imported = 0
    skipped = 0

    for mem in memories:
        result = store_memory(
            type=mem.get('type', 'general'),
            title=mem.get('title', ''),
            content=mem.get('content', ''),
            tags=mem.get('tags', []),
            metadata=mem.get('metadata', {}),
            id=mem.get('id'),
            skip_if_exists=skip_duplicates,
        )
        if result.get('created'):
            imported += 1
        else:
            skipped += 1

    rel_imported = 0
    for rel in relationships:
        if create_relationship(
            rel.get('source_id', ''),
            rel.get('target_id', ''),
            rel.get('relationship_type', 'context'),
            rel.get('description', ''),
        ):
            rel_imported += 1

    return {
        'memories_imported': imported,
        'memories_skipped': skipped,
        'relationships_imported': rel_imported,
    }


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------

def recall_memories(query: str, limit: int = 5) -> List[Dict]:
    """Search memories by substring match on title or content."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, type, title, content, tags, metadata, created_at
            FROM memories
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (f'%{query}%', f'%{query}%', limit),
        ).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def search_memories(
    tags: List[str] = None,
    type: str = None,
    project_id: str = None,
    limit: int = 10,
) -> List[Dict]:
    """Search by tags, type, or project. More precise than recall_memories."""
    conn = get_connection()
    try:
        conditions: List[str] = []
        params: List = []

        if tags:
            for tag in tags:
                conditions.append('tags LIKE ?')
                params.append(f'%"{tag}"%')

        if type:
            conditions.append('type = ?')
            params.append(type)

        if project_id:
            conditions.append('tags LIKE ?')
            params.append(f'%"{project_id}"%')

        where = ' AND '.join(conditions) if conditions else '1=1'
        params.append(limit)

        rows = conn.execute(
            f"""
            SELECT id, type, title, content, tags, metadata, created_at
            FROM memories
            WHERE {where}
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_memory(id: str) -> Optional[Dict]:
    """Get a single memory by ID."""
    conn = get_connection()
    try:
        row = conn.execute('SELECT * FROM memories WHERE id = ?', (id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def get_related_memories(id: str, depth: int = 1) -> List[Dict]:
    """Return memories related to `id` up to `depth` hops (max 3)."""
    conn = get_connection()
    try:
        visited = {id}
        result = []
        queue = [id]

        for _ in range(max(1, min(depth, 3))):
            next_queue = []
            for current_id in queue:
                placeholders = ','.join('?' * len(visited))
                rows = conn.execute(
                    f"""
                    SELECT m.id, m.type, m.title, m.content, m.tags, m.metadata, m.created_at,
                           r.relationship_type, r.description AS rel_description
                    FROM relationships r
                    JOIN memories m ON (
                        (r.source_id = ? AND m.id = r.target_id) OR
                        (r.target_id = ? AND m.id = r.source_id)
                    )
                    WHERE m.id NOT IN ({placeholders})
                    """,
                    [current_id, current_id] + list(visited),
                ).fetchall()

                for row in rows:
                    mem = _row_to_dict(row)
                    mem['_relationship'] = {
                        'type': row['relationship_type'],
                        'description': row['rel_description'],
                    }
                    result.append(mem)
                    visited.add(row['id'])
                    next_queue.append(row['id'])
            queue = next_queue

        return result
    finally:
        conn.close()


def get_stats() -> Dict:
    """Return database statistics."""
    conn = get_connection()
    try:
        total = conn.execute('SELECT COUNT(*) FROM memories').fetchone()[0]
        by_type: Dict[str, int] = {}
        for row in conn.execute(
            'SELECT type, COUNT(*) AS cnt FROM memories GROUP BY type ORDER BY cnt DESC'
        ).fetchall():
            by_type[row['type']] = row['cnt']
        rel_count = conn.execute('SELECT COUNT(*) FROM relationships').fetchone()[0]
        return {
            'total_memories': total,
            'by_type': by_type,
            'relationships': rel_count,
            'db_path': str(DB_PATH),
        }
    finally:
        conn.close()
