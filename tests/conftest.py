# ============================================================
# Globaler Test-Bootstrap (pytest):
#
# 1. CI-Fix "Config file not found at ~/.selma/selma.json":
#    Module wie selma.gateway rufen beim Import load_config() auf.
#    Lokale Repo-Runs finden ./.selma/selma.json (gitignored, aber da),
#    GitHub-Runner nicht -> resolve_state_dir() fällt auf ~/.selma zurück
#    -> FileNotFoundError beim Collection. Hier ein minimales, gitignored
#    State-Dir mit gültiger selma.json bereitstellen, NUR wenn keins
#    gesetzt/vorhanden ist. Tests, die ihre eigene Isolation brauchen
#    (test_unit_gateway, test_unit_session_store …), setzen
#    SELMA_STATE_DIR selbst und bleiben unaffected.
#
# 2. CI-Fix "images/selma.png not found" (Streamlit-App-Tests):
#    /images/ ist gitignored (Setup-Artefakt). Der GitHub-Runner hat
#    daher KEIN images/ im Repo-Root, AppTest-Runs des Dashboards
#    crashen in st.sidebar.image(...). Wenn das Repo-Root-Image fehlt,
#    wird es aus setup/images/selma.png (versioniert) kopiert.
# ============================================================

import json
import os
import shutil
from pathlib import Path

_MINIMAL_CONFIG = {
    "agent": {"id": "main", "name": "Selma"},
    "model": {"model": "test/model", "timeout_seconds": 2, "thinking": "off"},
    "channels": {"webchat": {"enabled": True}, "telegram": {"enabled": False}},
    "heartbeat": {"every": "0m", "target": "none"},
}


def _ensure_state_dir() -> None:
    state_dir = Path(os.environ.get("SELMA_STATE_DIR", "").strip() or "~/.selma").expanduser()
    cfg = state_dir / "selma.json"
    if not cfg.exists():
        state_dir.mkdir(parents=True, exist_ok=True)
        cfg.write_text(json.dumps(_MINIMAL_CONFIG), encoding="utf-8")


def _ensure_repo_image() -> None:
    """images/selma.png im Repo-Root bereitstellen (gitignored → fehlt im CI-Checkout)."""
    repo_root = Path(__file__).resolve().parent.parent
    target = repo_root / "images" / "selma.png"
    if target.exists():
        return
    source = repo_root / "setup" / "images" / "selma.png"
    if source.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)


def pytest_configure(config):  # noqa: ARG001
    _ensure_state_dir()


# Auch für Aufrufe ohne pytest (z. B. direkte Module-Imports in Skripten)
_ensure_state_dir()
_ensure_repo_image()
