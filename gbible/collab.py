"""Shared-folder collaboration for study data.

There is no cloud service and no account here.  Two or more installs point at
the same folder (a shared drive, a mounted Nextcloud folder, a USB stick); each
one periodically reads the shared archive, merges it per record against its own
last synced state, and writes its own merged copy back.  Every record keeps the
device id of the last writer in ``sync_meta``, so contributions stay attributed.

This is asynchronous collaboration, not a live cursor or a chat: edits appear
on the other install on its next poll.  Deletions are never applied silently.
"""

from __future__ import annotations

from pathlib import Path

from . import db, gbz, sync, synctargets

K_FOLDER = "collab.folder"
K_LAST = "collab.last_sync"


def status() -> dict:
    folder = db.get_setting(K_FOLDER, "") or ""
    return {"ok": True, "enabled": bool(folder), "folder": folder,
            "last_sync": db.get_setting(K_LAST, 0) or 0,
            "device": gbz._sync.device_id(),
            "name": gbz.GBZ_NAME,
            "note": "Shared-folder collaboration: changes appear on the other "
                    "install within about ten seconds. Deletes are never applied."}


def configure(folder: str, enabled: bool = True) -> dict:
    folder = (folder or "").strip()
    if not enabled:
        db.set_setting(K_FOLDER, "")
        return status()
    if not folder or not Path(folder).expanduser().is_absolute():
        return {"ok": False, "error": "Give a full path to the shared folder."}
    p = Path(folder).expanduser()
    if not p.is_dir():
        return {"ok": False, "error": "That folder does not exist. "
                "Mount the shared drive first."}
    db.set_setting(K_FOLDER, str(p))
    return status()


def sync_now() -> dict:
    """Shared folders are just another target for the one sync engine."""
    st = status()
    if not st["enabled"]:
        return {"ok": False, "error": "Shared-folder collaboration is off."}
    try:
        target = synctargets.FilesystemTarget(st["folder"])
    except Exception as e:                                # noqa: BLE001
        return {"ok": False, "error": str(e)}
    cfg = sync.config()
    encrypt = bool(cfg.get("encrypt"))
    passphrase = sync.encryption_passphrase(cfg) if encrypt else ""
    try:
        result = sync.synchronize(target, apply_deletes=False,
                                  encrypt=encrypt, passphrase=passphrase)
    except Exception as e:                                # noqa: BLE001
        return {"ok": False, "error": f"Could not sync the shared folder: {e}"}
    db.set_setting(K_LAST, db.get_setting(sync.K_LAST_RUN, 0) or 0)
    result.update({"folder": st["folder"], "name": gbz.GBZ_NAME,
                   "device": gbz._sync.device_id()})
    return result
