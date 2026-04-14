"""
Command-line interface for MemoryGraph.

Usage:
  memorygraph                          Start MCP stdio server (Claude Code integration)
  memorygraph serve                    Start MCP stdio server
  memorygraph bootstrap <path>         Bootstrap a project
  memorygraph sync <path>              Incremental sync (new commits only)
  memorygraph import --input <file>    Import memories from JSON
  memorygraph status [path]            Show memory DB statistics
"""

import sys
import argparse
import json
from pathlib import Path


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_serve(_args) -> None:
    """Start MCP stdio server (Claude Code integration)."""
    from memorygraph.server import run
    run()


def cmd_bootstrap(args) -> None:
    """Bootstrap a project from git history + docs."""
    from memorygraph.bootstrap_project import bootstrap_project

    result = bootstrap_project(
        project_path=args.project_path,
        mode=args.mode,
        depth_months=args.depth_months,
        save_wiki=not args.no_wiki,
    )

    if result.get('status') == 'error':
        print(
            f"❌ Bootstrap failed: {result.get('message', result.get('error', 'unknown'))}",
            file=sys.stderr,
        )
        sys.exit(1)

    print(json.dumps(result, indent=2, default=str))


def cmd_sync(args) -> None:
    """Incremental sync (new commits only)."""
    from memorygraph.bootstrap_project import sync_project

    result = sync_project(
        project_path=args.project_path,
        force_full_bootstrap=args.force,
        save_wiki=not args.no_wiki,
    )
    print(json.dumps(result, indent=2, default=str))


def cmd_import(args) -> None:
    """Import memories from a JSON file."""
    from memorygraph import database as db

    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            payload = json.load(f)

        result = db.import_batch(
            memories=payload.get('memories', []),
            relationships=payload.get('relationships', []),
            skip_duplicates=args.skip_duplicates,
        )

        print(f"✓ Memories imported  : {result['memories_imported']} (skipped: {result['memories_skipped']})")
        print(f"✓ Relationships      : {result['relationships_imported']}")
    except Exception as e:
        print(f"❌ Import failed: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_status(args) -> None:
    """Show DB statistics."""
    from memorygraph import database as db

    stats = db.get_stats()
    print('📊 MemoryGraph Status')
    print(f"   DB path        : {stats['db_path']}")
    print(f"   Total memories : {stats['total_memories']}")
    print(f"   Relationships  : {stats['relationships']}")
    if stats.get('by_type'):
        print('   By type:')
        for mem_type, count in sorted(stats['by_type'].items(), key=lambda x: -x[1]):
            print(f"     {mem_type:<18} {count}")

    project_path = getattr(args, 'project_path', None)
    if project_path:
        project_id = Path(project_path).name
        memories = db.search_memories(project_id=project_id, limit=1000)
        print(f"\n   Project '{project_id}': {len(memories)} memories")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """
    Main entry point.
    No arguments → MCP server mode (required by Claude Code stdio integration).
    """
    if len(sys.argv) == 1:
        cmd_serve(None)
        return

    parser = argparse.ArgumentParser(
        prog='memorygraph',
        description='MemoryGraph — Semantic memory system for Claude Code',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  memorygraph                                  # start MCP server (Claude Code)
  memorygraph bootstrap /path/to/project       # full project bootstrap
  memorygraph sync /path/to/project            # incremental sync
  memorygraph status                           # show DB stats
  memorygraph status /path/to/project          # project-scoped stats
  memorygraph import --input memories.json     # import from JSON
        """,
    )

    subparsers = parser.add_subparsers(dest='command', metavar='command')

    # serve
    sp = subparsers.add_parser('serve', help='Start MCP stdio server')
    sp.set_defaults(func=cmd_serve)

    # bootstrap
    sp = subparsers.add_parser('bootstrap', help='Bootstrap a project from git history + docs')
    sp.add_argument('project_path', help='Path to project root (must be a git repo)')
    sp.add_argument(
        '--mode', choices=['new', 'retroactive'], default='retroactive',
        help='new=last 3 months | retroactive=full history (default)',
    )
    sp.add_argument('--depth-months', type=int, default=None, metavar='N',
                    help='Override commit depth in months')
    sp.add_argument('--no-wiki', action='store_true', help='Skip markdown wiki generation')
    sp.set_defaults(func=cmd_bootstrap)

    # sync
    sp = subparsers.add_parser('sync', help='Incremental sync (new commits only)')
    sp.add_argument('project_path', help='Path to project root')
    sp.add_argument('--force', action='store_true', help='Force full re-bootstrap')
    sp.add_argument('--no-wiki', action='store_true', help='Skip wiki generation')
    sp.set_defaults(func=cmd_sync)

    # import
    sp = subparsers.add_parser('import', help='Import memories from JSON')
    sp.add_argument('--format', choices=['json'], default='json', help='Input format (json)')
    sp.add_argument('--input', required=True, help='Input JSON file path')
    sp.add_argument(
        '--skip-duplicates', action='store_true', default=True,
        help='Skip memories that already exist (default: True)',
    )
    sp.set_defaults(func=cmd_import)

    # status
    sp = subparsers.add_parser('status', help='Show memory database statistics')
    sp.add_argument('project_path', nargs='?', help='Optional: scope stats to this project')
    sp.set_defaults(func=cmd_status)

    args = parser.parse_args()

    if not args.command:
        cmd_serve(None)
        return

    if hasattr(args, 'func'):
        args.func(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
