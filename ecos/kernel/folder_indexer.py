"""Windows-native local folder mounting and indexing with permission boundaries."""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Dict, Any, List
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from ..db.models import Document, MountedFolder
from .event_bus import event_bus

SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "build", "target", ".venv", "venv"}
INDEXABLE_EXTS = {
    ".md", ".txt", ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".yaml", ".yml",
    ".toml", ".csv", ".sql", ".html", ".css", ".rs",
}
MAX_FILES = 100
MAX_FILE_BYTES = 65_536


async def mount_and_index_folder(
    db: AsyncSession,
    project_id: str,
    folder_path: str,
    permission: str = "read",
) -> Dict[str, Any]:
    """Mount a local Windows folder onto a project and index its readable files."""
    resolved = Path(folder_path).expanduser().resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Folder does not exist or is not a directory: {folder_path}")

    perm = "read_write" if permission == "read_write" else "read"
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()

    existing_q = await db.execute(
        select(MountedFolder).filter(
            MountedFolder.project_id == project_id,
            MountedFolder.folder_path == str(resolved),
        )
    )
    mount = existing_q.scalars().first()
    if not mount:
        mount = MountedFolder(
            id=f"mnt_{uuid.uuid4().hex[:8]}",
            project_id=project_id,
            folder_path=str(resolved),
            permission=perm,
            indexed_files_count=0,
            last_indexed_at=now,
        )
        db.add(mount)
    else:
        mount.permission = perm
        mount.last_indexed_at = now

    indexed = 0
    for path in resolved.rglob("*"):
        if indexed >= MAX_FILES:
            break
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in INDEXABLE_EXTS:
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            content = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        rel_path = path.relative_to(resolved).as_posix()
        source_uri = f"file://{path.as_posix()}"

        doc_q = await db.execute(
            select(Document).filter(
                Document.project_id == project_id,
                Document.source_url == source_uri,
            )
        )
        doc = doc_q.scalars().first()
        if doc:
            doc.content = content
            doc.title = rel_path
        else:
            db.add(
                Document(
                    id=f"doc_{uuid.uuid4().hex[:8]}",
                    title=rel_path,
                    content=content,
                    source_url=source_uri,
                    project_id=project_id,
                )
            )
        indexed += 1

    mount.indexed_files_count = indexed
    await db.commit()
    await db.refresh(mount)

    await event_bus.emit_event(
        "ToolExecuted",
        {
            "tool": "mount_folder",
            "project_id": project_id,
            "folder_path": str(resolved),
            "permission": perm,
            "indexed_files": indexed,
        },
        module="Knowledge",
    )

    return {
        "id": mount.id,
        "project_id": mount.project_id,
        "folder_path": mount.folder_path,
        "permission": mount.permission,
        "indexed_files_count": mount.indexed_files_count,
        "last_indexed_at": mount.last_indexed_at,
    }
