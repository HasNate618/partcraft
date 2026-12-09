#!/usr/bin/env python3
"""Move the PartCraft repository and migrate Pi's project-scoped sessions.

Run this only after exiting Pi. The active session must not be moved while Pi is
still writing to it. Historical message bodies and tool outputs are preserved;
only project metadata and stored system-prompt cwd sections are updated.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

OLD_REPO = Path("/home/nate/Projects/stark")
NEW_REPO = Path("/home/nate/Projects/PartCraft")
SESSIONS_ROOT = Path("/home/nate/.pi/agent/sessions")
OLD_SESSIONS = SESSIONS_ROOT / "--home-nate-Projects-stark--"
NEW_SESSIONS = SESSIONS_ROOT / "--home-nate-Projects-PartCraft--"
BACKUP_SESSIONS = Path(
    "/home/nate/.pi/agent/sessions-backups/--home-nate-Projects-stark--.pre-partcraft"
)
HERDR_SESSION = Path("/home/nate/.config/herdr/session.json")
HERDR_BACKUP = Path("/home/nate/.config/herdr/session.json.pre-partcraft-backup")


def jsonl_files(root: Path) -> Iterator[Path]:
    yield from sorted(root.rglob("*.jsonl"))


def replace_cwd(value: object) -> object:
    if isinstance(value, str):
        return value.replace(str(OLD_REPO), str(NEW_REPO))
    return value


def migrate_entry(entry: dict) -> tuple[dict, int]:
    """Update only Pi metadata fields; leave transcript content untouched."""
    changed = 0
    if entry.get("type") == "session":
        if isinstance(entry.get("cwd"), str) and entry["cwd"].startswith(str(OLD_REPO)):
            entry["cwd"] = str(NEW_REPO) + entry["cwd"][len(str(OLD_REPO)) :]
            changed += 1
        parent = entry.get("parentSession")
        if isinstance(parent, str) and parent.startswith(f"{OLD_SESSIONS}/"):
            entry["parentSession"] = parent.replace(
                str(OLD_SESSIONS), str(NEW_SESSIONS), 1
            )
            changed += 1

    message = entry.get("message")
    if entry.get("type") == "message" and isinstance(message, dict):
        if message.get("role") == "system":
            sections = message.get("sections")
            if isinstance(sections, dict) and sections.get("cwd") is not None:
                updated = replace_cwd(sections["cwd"])
                if updated != sections["cwd"]:
                    sections["cwd"] = updated
                    changed += 1

    system_message = entry.get("systemMessage")
    if entry.get("type") == "compaction" and isinstance(system_message, dict):
        sections = system_message.get("sections")
        if isinstance(sections, dict) and sections.get("cwd") is not None:
            updated = replace_cwd(sections["cwd"])
            if updated != sections["cwd"]:
                sections["cwd"] = updated
                changed += 1

    return entry, changed


def rewrite_session(path: Path, destination: Path) -> tuple[int, int]:
    header_updates = 0
    cwd_section_updates = 0
    with path.open(encoding="utf-8") as source, destination.open(
        "w", encoding="utf-8", newline="\n"
    ) as target:
        for line in source:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                target.write(line)
                continue
            if not isinstance(entry, dict):
                target.write(line)
                continue
            updated, changed = migrate_entry(entry)
            if not changed:
                target.write(line)
                continue
            if updated.get("type") == "session":
                header_updates += changed
            else:
                cwd_section_updates += changed
            target.write(json.dumps(updated, ensure_ascii=False, separators=(",", ":")))
            target.write("\n")
    return header_updates, cwd_section_updates


def inspect_source() -> tuple[int, int, int, int]:
    files = list(jsonl_files(OLD_SESSIONS))
    session_headers = 0
    headers_with_old_cwd = 0
    parent_paths = 0
    system_cwd_sections = 0
    for path in files:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                if entry.get("type") == "session":
                    session_headers += 1
                    if isinstance(entry.get("cwd"), str) and entry["cwd"].startswith(
                        str(OLD_REPO)
                    ):
                        headers_with_old_cwd += 1
                    parent = entry.get("parentSession")
                    if isinstance(parent, str) and parent.startswith(f"{OLD_SESSIONS}/"):
                        parent_paths += 1
                message = entry.get("message")
                if (
                    entry.get("type") == "message"
                    and isinstance(message, dict)
                    and message.get("role") == "system"
                ):
                    sections = message.get("sections")
                    if isinstance(sections, dict) and str(OLD_REPO) in str(
                        sections.get("cwd", "")
                    ):
                        system_cwd_sections += 1
                system_message = entry.get("systemMessage")
                if entry.get("type") == "compaction" and isinstance(system_message, dict):
                    sections = system_message.get("sections")
                    if isinstance(sections, dict) and str(OLD_REPO) in str(
                        sections.get("cwd", "")
                    ):
                        system_cwd_sections += 1
    return len(files), session_headers, headers_with_old_cwd, parent_paths + system_cwd_sections


def validate_migrated(source: Path, destination: Path) -> tuple[int, int]:
    source_files = {path.relative_to(source) for path in jsonl_files(source)}
    destination_files = {path.relative_to(destination) for path in jsonl_files(destination)}
    if source_files != destination_files:
        raise RuntimeError("migrated session file set differs from the source")

    session_headers = 0
    migrated_headers = 0
    for relative in sorted(destination_files):
        path = destination / relative
        with path.open(encoding="utf-8") as handle:
            first_line = handle.readline()
        try:
            header = json.loads(first_line)
        except json.JSONDecodeError:
            continue
        if not isinstance(header, dict) or header.get("type") != "session":
            continue
        session_headers += 1
        if isinstance(header.get("cwd"), str) and header["cwd"].startswith(str(OLD_REPO)):
            raise RuntimeError(f"old cwd remains in {relative}")
        parent = header.get("parentSession")
        if isinstance(parent, str) and parent.startswith(f"{OLD_SESSIONS}/"):
            raise RuntimeError(f"old parentSession remains in {relative}")
        if isinstance(header.get("cwd"), str) and header["cwd"].startswith(str(NEW_REPO)):
            migrated_headers += 1
    return session_headers, migrated_headers


def migrate_sessions() -> tuple[int, int, int, int]:
    if BACKUP_SESSIONS.exists():
        raise RuntimeError(f"backup already exists: {BACKUP_SESSIONS}")
    temporary = SESSIONS_ROOT / f".{NEW_SESSIONS.name}.migrating"
    if temporary.exists():
        shutil.rmtree(temporary)

    shutil.copytree(OLD_SESSIONS, temporary)
    header_updates = 0
    cwd_section_updates = 0
    try:
        for source in jsonl_files(OLD_SESSIONS):
            relative = source.relative_to(OLD_SESSIONS)
            headers, cwd_sections = rewrite_session(source, temporary / relative)
            header_updates += headers
            cwd_section_updates += cwd_sections
        session_headers, migrated_headers = validate_migrated(OLD_SESSIONS, temporary)

        BACKUP_SESSIONS.parent.mkdir(parents=True, exist_ok=True)
        OLD_SESSIONS.rename(BACKUP_SESSIONS)
        try:
            temporary.rename(NEW_SESSIONS)
        except Exception:
            BACKUP_SESSIONS.rename(OLD_SESSIONS)
            raise
    except Exception:
        if temporary.exists():
            shutil.rmtree(temporary)
        raise

    return session_headers, migrated_headers, header_updates, cwd_section_updates


def replace_project_paths(value: object) -> tuple[object, int]:
    if isinstance(value, str):
        updated = value.replace(str(OLD_REPO), str(NEW_REPO))
        return updated, int(updated != value)
    if isinstance(value, list):
        count = 0
        result = []
        for item in value:
            updated, changed = replace_project_paths(item)
            result.append(updated)
            count += changed
        return result, count
    if isinstance(value, dict):
        count = 0
        result = {}
        for key, item in value.items():
            updated, changed = replace_project_paths(item)
            result[key] = updated
            count += changed
        return result, count
    return value, 0


def update_herdr_session() -> int:
    if not HERDR_SESSION.is_file():
        return 0
    data = json.loads(HERDR_SESSION.read_text(encoding="utf-8"))
    updated, count = replace_project_paths(data)
    if not count:
        return 0
    if HERDR_BACKUP.exists():
        raise RuntimeError(f"Herdr backup already exists: {HERDR_BACKUP}")
    shutil.copy2(HERDR_SESSION, HERDR_BACKUP)
    temporary = HERDR_SESSION.with_name(".session.json.partcraft-migrating")
    temporary.write_text(
        json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    temporary.replace(HERDR_SESSION)
    return count


def rebuild_environment() -> None:
    for name in (".venv", "dist"):
        path = NEW_REPO / name
        if path.exists():
            shutil.rmtree(path)
    subprocess.run(
        ["nix", "develop", "-c", "uv", "sync", "--python", "3.12"],
        cwd=NEW_REPO,
        check=True,
    )
    subprocess.run(["nix", "develop", "-c", "uv", "build"], cwd=NEW_REPO, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-exited",
        action="store_true",
        help="confirm Pi is fully exited before moving the active session",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="inspect and validate the migration without changing anything",
    )
    args = parser.parse_args()

    if not OLD_REPO.is_dir():
        raise RuntimeError(f"old repository not found: {OLD_REPO}")
    if NEW_REPO.exists():
        raise RuntimeError(f"target repository already exists: {NEW_REPO}")
    if not OLD_SESSIONS.is_dir():
        raise RuntimeError(f"old Pi session directory not found: {OLD_SESSIONS}")
    if NEW_SESSIONS.exists():
        raise RuntimeError(f"target Pi session directory already exists: {NEW_SESSIONS}")

    files, headers, old_cwd_headers, metadata_updates = inspect_source()
    print(f"Source: {files} JSONL files, {headers} session headers")
    print(f"Headers with old cwd: {old_cwd_headers}")
    print(f"Parent/system-cwd metadata updates: {metadata_updates}")
    if args.dry_run:
        if HERDR_SESSION.is_file():
            herdr_data = json.loads(HERDR_SESSION.read_text(encoding="utf-8"))
            _, herdr_updates = replace_project_paths(herdr_data)
            print(f"Active Herdr session path updates: {herdr_updates}")
        print("Dry run complete; no files moved or rewritten.")
        return 0
    if not args.confirm_exited:
        raise RuntimeError("refusing to migrate while Pi may be active; pass --confirm-exited")

    OLD_REPO.rename(NEW_REPO)
    print(f"Moved repository: {OLD_REPO} -> {NEW_REPO}")
    session_headers, migrated_headers, header_updates, cwd_section_updates = migrate_sessions()
    print(
        "Migrated Pi sessions: "
        f"{session_headers} headers, {migrated_headers} project cwd values, "
        f"{header_updates} header fields, {cwd_section_updates} system cwd sections"
    )
    print(f"Session backup: {BACKUP_SESSIONS}")

    herdr_updates = update_herdr_session()
    print(f"Updated active Herdr session paths: {herdr_updates}")
    if herdr_updates:
        print(f"Herdr backup: {HERDR_BACKUP}")

    rebuild_environment()
    print("Rebuilt .venv and dist/ from the new repository path.")
    print("Next:")
    print("  cd /home/nate/Projects/PartCraft")
    print("  pi --continue")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
