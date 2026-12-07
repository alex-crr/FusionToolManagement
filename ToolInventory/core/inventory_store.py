"""Reads/writes the shared inventory sidecar JSON with optimistic file locking."""
import json
import os
import socket
import time
from datetime import datetime, timezone

LOCK_STALE_SECONDS = 30
SCHEMA_VERSION = 1


class LockHeldError(Exception):
    """The inventory file is locked by another workstation."""

    def __init__(self, holder):
        self.holder = holder
        super().__init__(
            'Inventory is being edited by another user (%s) - try again.' % holder)


def empty_doc():
    return {
        'schema_version': SCHEMA_VERSION,
        'last_updated': None,
        'last_updated_by': None,
        'tools': {},
    }


def read_inventory(path):
    """Lockless read. Missing or unconfigured path -> empty document."""
    if not path or not os.path.exists(path):
        return empty_doc()
    with open(path, 'r', encoding='utf-8') as f:
        doc = json.load(f)
    doc.setdefault('tools', {})
    return doc


def update_tool(path, tool_id, on_hand, min_stock):
    """Read-modify-write a single tool's counts under the lock."""
    _acquire_lock(path)
    try:
        doc = read_inventory(path)
        doc['tools'][str(tool_id)] = {'on_hand': on_hand, 'min_stock': min_stock}
        doc['schema_version'] = SCHEMA_VERSION
        doc['last_updated'] = _utc_now_iso()
        doc['last_updated_by'] = socket.gethostname()
        _write_atomic(path, doc)
        return doc
    finally:
        _release_lock(path)


def _utc_now_iso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _lock_path(path):
    return path + '.lock'


def _lock_age_seconds(lock, content):
    """Compute lock age from embedded UTC timestamp (avoids SMB mtime skew),
    falling back to file mtime if unparseable."""
    parts = content.strip().rsplit(None, 1)
    if parts:
        ts_str = parts[-1]
        try:
            if ts_str.endswith('Z'):
                ts_str = ts_str[:-1] + '+00:00'
            dt = datetime.fromisoformat(ts_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return (datetime.now(timezone.utc) - dt).total_seconds()
        except ValueError:
            pass
    return time.time() - os.path.getmtime(lock)


def _acquire_lock(path):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    lock = _lock_path(path)
    for _ in range(2):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                f.write('%s %s' % (socket.gethostname(), _utc_now_iso()))
            return
        except FileExistsError:
            try:
                with open(lock, 'r', encoding='utf-8') as f:
                    content = f.read()
                holder = content.strip() or 'unknown'
                age = _lock_age_seconds(lock, content)
            except OSError:
                continue
            if age < LOCK_STALE_SECONDS:
                raise LockHeldError(holder)
            try:
                os.remove(lock)
            except OSError:
                pass
    raise LockHeldError('unknown')


def _release_lock(path):
    try:
        os.remove(_lock_path(path))
    except OSError:
        pass


def _write_atomic(path, doc):
    tmp = '%s.%s.tmp' % (path, os.getpid())
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(doc, f, indent=2)
        for attempt in range(3):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(0.05)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
