# Guía de instalación de Jarvis

**Jarvis · Nivel 1** es una app **local-first** en Python. No hay instalador `.exe/.msi`, no es extensión, no es `pip install .`, no usa `pyproject`. Se **clona**, se crea `.venv`, se instala `requirements.txt`, se configura `.env`, y se abre **`http://127.0.0.1:8014`**. 

**Repo público:** `https://github.com/mejiamunguiaricardo-beep/jarvis` (`main`). **No hay secretos en el repo**; `.env`, `searxng/.env`, `.jarvis-profile.json`, `.venv`, `node_modules`, `__pycache__`, logs son locales. 

**`README.md` dice “Preparación (Linux)”; la web solo se probó en Linux.** La guía de Windows es best-effort; **no se probó en Windows/VS Code**. 

---

## Requisitos

- **Python ≥3.10** (usa `str|None`; proyecto dice `3.10+`; no `3.9`; `.venv` aparte; no mezclar WSL/Windows). 
- **Ollama** + modelos. **Micrófono** + permisos. 
- **ffmpeg** (PATH) para web `/api/transcribe`. 
- **git**. 
- **Node.js/npm** **solo** para `node --check` / `npm run build`; **no** para servir. 
- CLI voz: **espeak-ng** (`espeak`) o **Piper**; `sounddevice` + **PortAudio**. 
- Web voz salida: **Fish Audio** + `FISH_API_KEY` (opcional para chat; `/api/speak` `500` sin ella; **consume créditos**; no frontend; no imprimir). 
- **SearXNG** opcional para **Modo investigación/Crear documento**. 

### Modelos Ollama
```bash
ollama pull qwen3:0.6b      # web normal por defecto (JARVIS_FAST_MODEL)
ollama pull qwen3.5:4b      # web investigación (JARVIS_RESEARCH_MODEL)
ollama pull llama3.2:3b     # CLI run_jarvis.py (OLLAMA_MODEL)
# opcional si se prefiere: ollama pull qwen3.5:2b  y JARVIS_FAST_MODEL=qwen3.5:2b
ollama serve                # o app Ollama
```
`OLLAMA_URL` web `http://127.0.0.1:11434`, CLI `http://localhost:11434`. 

### Paquetes
`requirements.txt`: `numpy`, `sounddevice`, `faster-whisper`, **`av<19`**. Python `pip install -r requirements.txt`. `sounddevice` no encuentra PortAudio → paquete del sistema / runtime Windows. `faster-whisper` **descarga `base` la primera vez**. `ffmpeg`. 

---

## Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git ffmpeg curl bash espeak-ng
# Ollama: https://ollama.com  → ollama --version ; ollama serve
ollama pull qwen3:0.6b && ollama pull qwen3.5:4b && ollama pull llama3.2:3b

git clone https://github.com/mejiamunguiaricardo-beep/jarvis.git
cd jarvis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# node --check web/main.js ; npm run build (en web/, si quieres verificar)

cp -n .env.example .env 2>/dev/null || true   # editar .env; NUNCA commitear
# .env (local, opcional salvo FISH_API_KEY):
# JARVIS_LANGUAGE=es
# JARVIS_OLLAMA_TIMEOUT=240
# JARVIS_OLLAMA_KEEP_ALIVE=30m
# JARVIS_FAST_MODEL=qwen3:0.6b
# JARVIS_RESEARCH_MODEL=qwen3.5:4b
# OLLAMA_URL=http://127.0.0.1:11434
# FISH_API_KEY=...          # web TTS; consume créditos
# FISH_TTS_MODEL=s2.1-pro-free
# FISH_TTS_VOICE_ID=ae74d1059517440aa6e5d2d50598d179
# SEARXNG_URL=http://127.0.0.1:8080

bash abrir_jarvis.sh          # recomendado; o: python run_web.py
# python run_jarvis.py        # CLI push-to-talk
```
Abrir `http://127.0.0.1:8014`. `abrir_jarvis.sh` `set -u`, `.venv/bin/python`, `ollama serve`, `podman-compose`, `nohup`, `curl`, `xdg-open`, `.jarvis-web.log`, `.ollama-web.log`. 

---

## Windows

**No hay `.ps1`, `.bat`, `.exe`, `.msi`, no se probó.** 

### A) Recomendado para clase: **WSL2 Ubuntu + VS Code Remote - WSL**
Sigue **Linux** dentro de WSL. 
```powershell
wsl --install -d Ubuntu      # reiniciar
# abrir Ubuntu; crear .venv dentro de WSL; no mezclar .venv de Windows
# VS Code → Remote - WSL → abrir carpeta en WSL
```
- Ollama en WSL (`ollama serve`) o Windows; si no resuelve `127.0.0.1`, usar `OLLAMA_URL`. 
- `xdg-open` no es nativo; usar navegador Windows `http://127.0.0.1:8014`. 

### B) **Windows nativo + VS Code + PowerShell**
```powershell
winget install Python.Python.3.12
winget install Git.Git
winget install Gyan.FFmpeg          # o scoop/chocolatey ffmpeg
# Ollama Windows: https://ollama.com ; ollama pull qwen3:0.6b ; ollama pull qwen3.5:4b ; ollama pull llama3.2:3b

git clone https://github.com/mejiamunguiaricardo-beep/jarvis.git
cd jarvis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# .env local (no commitear): JARVIS_LANGUAGE=es ; FISH_API_KEY=... ; etc.
python run_web.py                   # http://127.0.0.1:8014
# python run_jarvis.py              # CLI
```
- `.venv` Windows `.venv\Scripts\python.exe`; no `.venv/bin/python`. 
- **`abrir_jarvis.sh` NO corre en PowerShell**; usar **Git Bash** o **WSL** (`bash abrir_jarvis.sh`). `xdg-open`, `nohup`, `[[ ]]`, `.venv/bin/python`. 
- SearXNG Windows: **Podman Desktop** + `podman-compose` + `searxng/compose.yaml`, `SEARXNG_SECRET` `searxng/.env`, o `SEARXNG_URL`; si no, desactivar investigación. 
- `.docx` `Path.home()/"Descargas"` fallback `Downloads`. 

### C) **VS Code**
- VS Code + extensión **Python**, abrir carpeta, elegir intérprete `.venv`. 
- Terminal PowerShell / Git Bash / WSL. `Ctrl+\``. 
- `Run and Debug` `python run_web.py` o `python run_jarvis.py`. 
- `Simple Browser` / navegador `http://127.0.0.1:8014`. 
- `npm run build` en `web/` = `node --check main.js`. 
- **No hay** `.vscode`, `launch.json`, `tasks.json`, `.code-workspace`. 

---

## Modo investigación web (opcional, no 100% offline)

1. **SearXNG** local `http://127.0.0.1:8080`, `format=json`. 
2. `searxng/` Podman Compose: `podman`, `podman-compose`. `searxng/.env` `SEARXNG_SECRET`, no commitear. 
3. `podman-compose up -d`. `SEARXNG_URL`. `searxng/settings.yml` habilita `json`, `limiter=false`. 
4. Si SearXNG no responde → error / sin fuentes; `document_mode` tolera vacío. 
SearXNG consulta motores externos. 

## Voz (opcional)

- **CLI:** `python run_jarvis.py`, Enter/Enter, `salir`. `espeak-ng`/`espeak` o Piper `PIPER_VOICE`, `JARVIS_TTS`, `JARVIS_TTS_VOICE`, `JARVIS_LANGUAGE`. 
- **Web:** micrófono + `ffmpeg`; `POST /api/speak` **Fish Audio** `FISH_API_KEY`, `FISH_TTS_MODEL`, `FISH_TTS_VOICE_ID`, `es-MX`, `mp3`, **consume créditos**; **no TTS local en web**. 

## Configuración `.env`

`load_local_env()` lee `.env`, `setdefault`, `strip("\"'")`, **solo claves permitidas**, **no commitear**. 
`FISH_API_KEY`, `SEARXNG_URL`, `OLLAMA_URL`, `OLLAMA_MODEL`, `JARVIS_FAST_MODEL`, `JARVIS_RESEARCH_MODEL`, `JARVIS_WHISPER_MODEL`, `JARVIS_WHISPER_DEVICE`, `JARVIS_WHISPER_COMPUTE`, `FISH_TTS_MODEL`, `FISH_TTS_VOICE_ID`, `JARVIS_LANGUAGE`, `JARVIS_OLLAMA_TIMEOUT`, `JARVIS_OLLAMA_KEEP_ALIVE`. 
**No** en frontend. `searxng/.env` `SEARXNG_SECRET`. `.jarvis-profile.json` personal. 

## Jarvis Agente (opcional)

- `python run_agent.py "tu petición"`.
- `POST http://127.0.0.1:8014/api/agent` `{"question":"...","messages":[],"max_steps":6}`.
- Ollama + modelo agente `JARVIS_AGENT_MODEL`/`JARVIS_RESEARCH_MODEL`.
- Tools seguras `list_files`,`read_file`,`search_text`,`web_search`(SearXNG),`write_memory`. **No shell, no delete, no write project, no secrets.** `.jarvis-memory.json`.
- No garantiza `tool_calls` en todos los modelos Ollama; **no probado en vivo contra todos los modelos**.

## Verificación

```bash
python -m compileall -q jarvis run_web.py run_jarvis.py run_agent.py
python -m unittest discover -s tests -v
node --check web/main.js          # o cd web && npm run build
curl -fsS http://127.0.0.1:8014/api/health
# POST /api/chat ...
```
CI `.github/workflows/ci.yml`. 

## No es…

No instalador, no `pyproject`, no `pip install .`, no `Docker`, no `.env.example` original (si se crea, no commitear secretos), no `CONTRIBUTING`... no garantía Windows/macOS. 

## Bajo RAM (sin sustituir Ollama)

No hace falta cambiar de motor. `llama-server` (Ollama) carga el modelo en RAM.
```bash
ollama ps
ollama stop qwen3.5:2b      # o: ollama stop all
```
`.env` local (no commitear; reiniciar Jarvis):
```bash
JARVIS_OLLAMA_KEEP_ALIVE=5m   # def 5m; 0 descarga tras responder
JARVIS_FAST_MODEL=qwen3:0.6b
JARVIS_RESEARCH_MODEL=qwen3.5:2b
JARVIS_AGENT_MODEL=qwen3.5:2b
```
No hay servidor OpenAI `/v1` integrado; sustituir Ollama requiere adaptar `/api/chat`,`/api/tags`,`tool_calls`.


## Si Jarvis corta respuestas

`num_predict` bajo. Ajustar `.env`: `JARVIS_NUM_PREDICT=1024` (def 1024), `JARVIS_NUM_CTX=8192`; reiniciar. `document_mode` `2200`, `document_request` `1200`, investigación `max(640,JARVIS_NUM_PREDICT)`. `no streaming`.
