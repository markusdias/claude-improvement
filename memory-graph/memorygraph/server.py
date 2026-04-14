"""
MCP stdio server for MemoryGraph.

Provides 9 tools for storing and querying semantic memories across projects.
Started automatically when Claude Code calls `memorygraph` with no arguments.

Tools:
  store_memory          Store a new memory
  recall_memories       Keyword/phrase search
  search_memories       Tag/type/project search (more precise)
  get_memory            Fetch by ID
  update_memory         Update content, tags, or metadata
  get_related_memories  Traverse relationship graph
  create_relationship   Link two memories
  contextual_search     Project-scoped search
  get_stats             DB statistics
"""

from typing import List, Optional

from mcp.server.fastmcp import FastMCP

from memorygraph import database as db

mcp = FastMCP("memorygraph")


@mcp.tool()
def store_memory(
    type: str,
    title: str,
    content: str = '',
    tags: Optional[List[str]] = None,
    metadata: Optional[dict] = None,
) -> dict:
    """
    Store a memory in the graph.

    type: decision | pattern | warning | invariant | context | technology | solution | general
    tags: domain labels, always include project name (e.g. ["faqzap", "auth"])
    metadata: arbitrary key-value pairs (date, hash, author, etc.)

    Returns {id, created: bool}
    """
    return db.store_memory(
        type=type,
        title=title,
        content=content,
        tags=tags or [],
        metadata=metadata or {},
    )


@mcp.tool()
def recall_memories(query: str, limit: int = 5) -> list:
    """
    Search memories by keyword or phrase in title or content.
    Less precise than search_memories — use when you don't know the exact tags.
    """
    return db.recall_memories(query=query, limit=limit)


@mcp.tool()
def search_memories(
    tags: Optional[List[str]] = None,
    type: Optional[str] = None,
    project_id: Optional[str] = None,
    limit: int = 10,
) -> list:
    """
    Search memories by tags, type, or project_id.
    More reliable than recall_memories for project-scoped or type-filtered queries.

    Examples:
      search_memories(tags=["smart-dispatch"])
      search_memories(type="warning", project_id="orchai")
      search_memories(project_id="faqzap", limit=20)
    """
    return db.search_memories(tags=tags, type=type, project_id=project_id, limit=limit)


@mcp.tool()
def get_memory(id: str) -> Optional[dict]:
    """Get a specific memory by ID. Returns None if not found."""
    return db.get_memory(id=id)


@mcp.tool()
def update_memory(
    id: str,
    content: Optional[str] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[dict] = None,
) -> dict:
    """
    Update an existing memory's content, tags, or metadata.
    Only provided fields are updated; omitted fields keep their current values.
    """
    return db.update_memory(id=id, content=content, tags=tags, metadata=metadata)


@mcp.tool()
def get_related_memories(id: str, depth: int = 1) -> list:
    """
    Traverse the relationship graph to find memories connected to a given ID.
    depth=1 returns direct neighbours; depth=2 returns neighbours-of-neighbours (max 3).
    Each result includes a _relationship field with {type, description}.
    """
    return db.get_related_memories(id=id, depth=depth)


@mcp.tool()
def create_relationship(
    source_id: str,
    target_id: str,
    relationship_type: str,
    description: str = '',
) -> bool:
    """
    Link two memories with a typed relationship.

    Common relationship types:
      SOLVES      — memory B resolves problem described in A
      RELATED_TO  — loosely related
      CONTEXT     — A provides background for B
      CAUSAL      — A caused B (e.g. bug caused pattern change)
      LEARNING    — A teaches/informs B
    """
    return db.create_relationship(
        source_id=source_id,
        target_id=target_id,
        relationship_type=relationship_type,
        description=description,
    )


@mcp.tool()
def contextual_search(query: str, project_id: Optional[str] = None, limit: int = 5) -> list:
    """
    Project-scoped search combining tag filtering and keyword matching.
    Use this as the primary tool when you need context for a specific task.

    project_id: project directory name (e.g. "orchai", "faqzap")
    query: keywords from the current task
    """
    if project_id:
        candidates = db.search_memories(tags=[project_id], limit=limit * 3)
        if query:
            query_lower = query.lower()
            candidates = [
                r for r in candidates
                if query_lower in r.get('title', '').lower()
                or query_lower in r.get('content', '').lower()
            ][:limit]
        return candidates
    return db.recall_memories(query=query, limit=limit)


@mcp.tool()
def get_stats() -> dict:
    """
    Return database statistics.
    Useful for verifying bootstrap results or checking coverage.
    Returns {total_memories, by_type, relationships, db_path}
    """
    return db.get_stats()


def run() -> None:
    """Start the MCP stdio server (blocking)."""
    mcp.run()
