# Selma auf einem ANDEREN Rechner installieren

Stand: 2026-12-18, Repo-Stand `4487d53` (Version 0.3.0, Working tree sauber).
Annahme: `ssh rolf@cirrus7` funktioniert; Ollama läuft auf cirrus7 in Docker-Container `selma-ollama` (Port 11434).

Es gibt **drei Wege** — je nachdem, was der andere Rechner sein soll:

---

## Weg A — Nur ausführen (einfachster Weg, 1 Schritt)

Der andere Rechner bekommt das komplette Repo per rsync und startet daraus direkt:

```bash
# VOM ZIELRECHNER aus (oder scp/rsync in umgekehrte Richtung, egal):
rsync -a --exclude venv --exclude .venv --exclude build --exclude dist \
    --exclude .pytest_cache --exclude .mypy_cache --exclude .ruff_cache \
    --exclude .coverage --exclude __pycache__ --exclude '*.log' \
    --exclude .git \
    rolf@cirrus7:~/workspace/selma ~/workspace/selma
```

⚠️ **`.selma/` bewusst NICHT exclude-n** — dort liegt `selma.json` (Modell, Port,
Agent-Name) und der Memory-Workspace. Ohne den läuft selma ohne Konfiguration an.
(Der `.selma/`-Ordner IM Repo-Root ist der Workspace, kein Build-Müll.)

Dann auf dem Zielrechner:

```bash
cd ~/workspace/selma
python3 -m venv venv               # Python >= 3.13 nötig (pyproject: requires-python)
venv/bin/pip install .            # installiert selma + deps aus dem lokalen Repo
./start.sh
```

`start.sh` startet Phoenix (nur wenn nicht schon vorhanden) + Gateway + Streamlit.
Der lokale Repo-Code landet dabei als **normale Kopie** in site-packages
(`pip install .`, nicht `-e`) — identisches Muster wie in den Schwester-Projekten.

---

## Weg B — Nur das Wheel (minimal, ohne Repo-Quellen)

Wenn der Zielrechner selma nur *nutzen* soll (kein Entwickeln):

```bash
# vom Zielrechner:
scp rolf@cirrus7:~/workspace/selma/dist/selma-0.3.0-py3-none-any.whl .
python3 -m venv venv
venv/bin/pip install ./selma-0.3.0-py3-none-any.whl
```

Aber Achtung: `selma-setup` (Templates, Skills, `images/selma.png`) braucht
`setup/`-Dateien, die **nicht im Wheel** sind. Für einen vollwertigen Workspace
dann `setup/` nachziehen (`scp -r rolf@cirrus7:~/workspace/selma/setup .`) und
`venv/bin/selma-setup` im Projektroot ausführen. Für den Alltag reicht aber:
Weg A oder C.

---

## Weg C — Eigenes, sauberes Projekt (empfohlen, wenn der Zielrechner ein "neues" Projekt werden soll)

Das ist exakt der Weg, den `create_new_selma_project.sh` für Schwester-Projekte
(flohmarkt, socialmedia, …) geht. Voraussetzung: Das **ganze Repo** liegt auf dem
Zielrechner (Weg A, oder `git clone` wenn das Repo dort eh erreichbar ist):

```bash
cd ~/workspace/selma
./create_new_selma_project.sh meinname 8100
```

Das Skript erledigt automatisch:
- eigenes `venv/` mit selma als Wheel-Kopie (`selma_venv_setup.sh`),
- eigenen `.selma/`-Workspace (selma.json mit eigenem Gateway-Port, Templates, Skills, images/),
- `setup/`-Verzeichnis + `selma-setup`,
- Eintrag in `~/workspace/SELMA_REGISTRY.md`.

Danach: `~/workspace/meinname/start.sh` → Gateway :8100, Streamlit :8501, Phoenix :6006.

---

## Ollama-Zugriff konfigurieren (der eigentliche Knackpunkt)

`selma.json` verweist auf `ollama_base_url: http://localhost:11434/v1`.
Das passt nur, wenn auf dem Zielrechner selbst ein Ollama lauscht. Optionen:

### Option 1 — SSH-Tunnel zu cirrus7 (kein Ollama auf dem Zielrechner)

Auf dem Zielrechner (pro Sitzung, oder als `~/.ssh/config`-Eintrag mit
`LocalForward 11434 localhost:11434` persistent):

```bash
ssh -N -L 11434:localhost:11434 rolf@cirrus7 &
```

Dann zeigt `http://localhost:11434/v1` auf cirrus7s Container — **keine
Konfig-Änderung in selma.json nötig.** Verifizieren:

```bash
curl -s http://localhost:11434/api/tags | head -c 300
# muss qwen4:35B-A3B etc. auflisten
```

### Option 2 — Eigenes Ollama auf dem Zielrechner

`docker-compose.yml` aus dem Repo mitnehmen:

```bash
cd ~/workspace/selma && docker compose up -d
docker exec selma-ollama ollama pull qwen4:35b-a3b   # oder kleineres Modell, s. Hinweis unten
```

Achtung VRAM/Disk: `qwen4:35B-A3B` ist **36 GB**. Ggf. lieber `qwen3.8:27b`
ziehen und in `.selma/selma.json` → `model.model` anpassen.

### Option 3 — Hybrid

Ollama bleibt auf cirrus7, aber `ollama_base_url` in der Ziel-`selma.json`
auf `http://cirrus7:11434/v1` setzen (nur wenn Port im Netz erreichbar ist —
der Container lauscht auf 0.0.0.0:11434, Firewall beachten). SSH-Tunnel
(Option 1) ist sicherer und firewall-frei.

---

## Checkliste nach der Installation

```bash
cd <projekt>
source venv/bin/activate
python -c "import selma; print(selma.__version__)"     # → 0.3.0
curl -s http://localhost:11434/api/tags | head -c 200  # Ollama erreichbar?
./start.sh                                              # Gateway + Streamlit
# Dashboard: http://localhost:8501  (nie 127.0.0.1 — Origin, MEMORY #19)
# WebChat:   http://localhost:8001 (Port aus selma.json)
```

Bei 0.3.0 gilt die Logging-Regel (MEMORY #28): `start.sh` loggt via
`>> gateway.log 2>&1`, `run_gateway()` hängt KEINEN FileHandler an — auf dem
Zielrechner nicht "korrigieren", sonst Logzeilen 2×.
