# Guía de instalación de Jarvis · MK 2

**Jarvis MK 2** es una app **local-first** en Python. No hay instalador `.exe`/`.msi`, no es extensión, no es `pip install .` y no usa `pyproject` para instalarse: se **clona**, se crea `.venv`, se instala `requirements.txt`, se configura `.env` y se abre **`http://127.0.0.1:8014`**.

**Repo público:** `https://github.com/mejiamunguiaricardo-beep/jarvis` (rama `main`, licencia MIT). **No hay secretos en el repo**; `.env`, `searxng/.env`, `.jarvis-profile.json`, `.jarvis-memory.json`, `.venv`, `node_modules`, `__pycache__`, logs y cachés son locales.

**`README.md` dice «Preparación (Linux)»; la web solo se probó en Linux.** La guía de Windows es *best-effort*; **no se probó en Windows/VS Code**.

---

## Requisitos

| Requisito | Versión / detalle | Para qué |
|---|---|---|
| Python | **3.10 o posterior** (probado con 3.10) | Todo el proyecto; usa `str\|None` y dataclasses |
| `git` | cualquier | Clonar el repo |
| Ollama | última | LLM local (`/api/chat`) |
| Micrófono + PortAudio | — | CLI por voz y STT |
| `ffmpeg` | en el `PATH` | Web `/api/transcribe` (webm → wav) |
| Node.js/npm | solo para `node --check` / `npm run build` | Verificar sintaxis de `web/main.js`; **no** sirve la interfaz |
| `espeak-ng` o Piper | opcional | Voz local (CLI y web) |
| Fish Audio | opcional, con `FISH_API_KEY` | Voz de la web (consume créditos) |
| SearXNG | opcional | Modo investigación / crear documento / `web_search` |
| Clave Tavily o Brave | opcional, gratis | Respaldo de búsqueda si SearXNG no está (solo la clave en `.env`) |
| `sympy>=1.12` | en `requirements.txt` | Motor de cálculo diferencial |

### Modelos Ollama

```bash
ollama pull qwen3:0.6b        # web: modo normal y streaming (JARVIS_FAST_MODEL)
ollama pull qwen3.5:4b        # web: investigación, documento, respuesta directa y agente
ollama pull llama3.2:3b       # CLI por voz: run_jarvis.py (OLLAMA_MODEL)
ollama pull nomic-embed-text  # opcional: embeddings de la memoria local
ollama serve                 # o abre la app de Ollama
```

`OLLAMA_URL` en la web es `http://127.0.0.1:11434`; en la CLI por defecto `http://localhost:11434`.

### Paquetes Python

- `requirements.txt`: `numpy`, `sounddevice`, `faster-whisper`, `sympy>=1.12`, **`av<19`** (Faster-Whisper 1.2.1 sigue pasando `metadata_errors` a `av.open`, que PyAV 19 eliminó; el código incluye un shim de compatibilidad).
- `requirements-dev.txt` (opcional): `ruff>=0.6`, `pytest>=8`, `mypy>=1.10`.
- `requirements-voice.txt` (opcional): `piper-tts>=1.9` para voz local con Piper.
- `sounddevice` necesita PortAudio del sistema (o el runtime correspondiente en Windows).
- `faster-whisper` **descarga el modelo `base` la primera vez** que transcribes.

---

## Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git ffmpeg curl bash espeak-ng
# Ollama: https://ollama.com  → ollama --version ; ollama serve
ollama pull qwen3:0.6b && ollama pull qwen3.5:4b && ollama pull llama3.2:3b
ollama pull nomic-embed-text

git clone https://github.com/mejiamunguiaricardo-beep/jarvis.git
cd jarvis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# opcional: pip install -r requirements-dev.txt  (ruff/pytest/mypy)
# opcional: pip install -r requirements-voice.txt  (Piper)

cp -n .env.example .env 2>/dev/null || true   # editar .env; NUNCA commitear
bash abrir_jarvis.sh          # recomendado; o: python run_web.py
# python run_jarvis.py        # CLI push-to-talk
# python run_agent.py "lista los archivos del proyecto"
```

Abre `http://127.0.0.1:8014`. `abrir_jarvis.sh` usa `set -u`, arranca `ollama serve` si hace falta, intenta levantar SearXNG con `podman-compose` si existe `searxng/.env`, lanza `run_web.py` con `nohup` (registros en `.jarvis-web.log` y `.ollama-web.log`), espera `/api/health` y abre el navegador con `xdg-open`.

### Arch/CachyOS (SearXNG con Podman)

```bash
sudo pacman -S podman podman-compose
cd ~/Descargas/jarvis/searxng
printf 'SEARXNG_SECRET=%s\n' "$(openssl rand -hex 32)" > .env
podman-compose up -d
curl -fsS 'http://127.0.0.1:8080/search?q=jarvis&format=json' | head
```

`searxng/settings.yml` ya habilita el formato JSON y desactiva el limiter. Cuando `podman-compose` y el `.env` existan, `abrir_jarvis.sh` intentará iniciar SearXNG automáticamente.

---

## Windows

**No hay `.ps1`, `.bat`, `.exe`, `.msi`; no se probó en Windows.**

### A) Recomendado para clase: **WSL2 Ubuntu + VS Code Remote - WSL**

```powershell
wsl --install -d Ubuntu      # reiniciar
# abrir Ubuntu; crear .venv dentro de WSL; NO mezclar .venv de Windows
# VS Code → Remote - WSL → abrir la carpeta en WSL
```

- Sigue la sección **Linux** dentro de WSL.
- Ollama puede correr en WSL o en Windows; si no resuelve `127.0.0.1`, ajusta `OLLAMA_URL` en `.env`.
- `xdg-open` no es nativo: abre `http://127.0.0.1:8014` desde el navegador de Windows.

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
# python run_agent.py "tu petición" # agente
```

- El `.venv` de Windows usa `.venv\Scripts\python.exe`; el de Linux `.venv/bin/python`. No mezclarlos.
- **`abrir_jarvis.sh` NO corre en PowerShell**: usa **Git Bash** o **WSL** (`bash abrir_jarvis.sh`). Usa `xdg-open`, `nohup`, `[[ ]]` y `.venv/bin/python`.
- SearXNG en Windows: **Podman Desktop** + `podman-compose` + `searxng/compose.yaml` con `SEARXNG_SECRET` en `searxng/.env`; si no, desactiva la investigación.
- Los `.docx` se guardan en `Path.home()/"Descargas"` (fallback `Downloads`).

### C) **VS Code**

- Extensión **Python**, abrir la carpeta, elegir intérprete `.venv`.
- Terminal: PowerShell / Git Bash / WSL (`Ctrl+\``).
- `Run and Debug` → `python run_web.py`, `python run_jarvis.py` o `python run_agent.py`.
- `Simple Browser` / navegador → `http://127.0.0.1:8014`.
- `npm run build` en `web/` = `node --check main.js`.
- **No hay** `.vscode`, `launch.json`, `tasks.json` ni `.code-workspace`.

---

## Modo investigación web (opcional, no 100% offline)

El orden por defecto es **`JARVIS_SEARCH=auto`**: SearXNG local → Tavily → Brave (los dos últimos solo si tienen clave). Si el primero falla o está vacío, Jarvis intenta el siguiente.

**Opción A — SearXNG local (sin claves):**

1. **SearXNG** local en `http://127.0.0.1:8080` con `format=json`.
2. `searxng/` usa Podman Compose: `podman`, `podman-compose`. `searxng/.env` lleva `SEARXNG_SECRET` (no commitear).
3. `podman-compose up -d` y comprueba `SEARXNG_URL`.

**Opción B — API en la nube (clave gratis, sin contenedores):**

1. Crea una clave gratuita en [app.tavily.com](https://app.tavily.com) (≈1000 búsquedas/mes) o en [Brave Search API](https://brave.com/search/api/) (free tier).
2. Agrégala en `.env`: `TAVILY_API_KEY=tvly-…` o `BRAVE_API_KEY=…`.
3. Con `JARVIS_SEARCH=auto` se usa **solo si SearXNG falla**; con `JARVIS_SEARCH=tavily` (o `brave`) se usa directamente; con `off` se desactiva la búsqueda.

Si ningún proveedor responde, Jarvis responde «Búsqueda web no disponible: …» y en modo documento sigue con vacío (sin inventar fuentes).

Los datos de búsqueda salen de tu máquina: SearXNG consulta motores externos, y Tavily/Brave reciben tu consulta (además de la voz de Fish Audio). `GET /api/health` muestra `search: {mode, searxng, tavily, brave}` sin exponer claves.

## Voz (opcional)

- **CLI:** `python run_jarvis.py`, Enter/Enter, «salir». Motores `JARVIS_TTS=auto|piper|espeak|off`; Piper necesita un modelo `.onnx` en `PIPER_VOICE` (busca en `~/.local/share/jarvis/piper/voices/`, `~/.local/share/piper/voices/` o `voices/`; voz por defecto `es_ES-davefx-medium.onnx`). espeak-ng usa `JARVIS_TTS_VOICE` (por defecto `es`).
- **Web:** micrófono + `ffmpeg` para transcribir. Para hablar, `POST /api/speak` usa **Fish Audio** si hay `FISH_API_KEY` (`FISH_TTS_MODEL`, `FISH_TTS_VOICE_ID`, `es-MX`, mp3, consume créditos) y **cae automáticamente a voz local** (Piper/espeak → WAV) si Fish falla o no hay clave. `JARVIS_TTS=off` desactiva la voz. En la CLI, Fish no está disponible: usa solo Piper/espeak.

## Configuración `.env`

`jarvis/envfile.py` (`load_local_env()`) lee `.env` de la raíz, usa `setdefault`, limpia comillas y **solo acepta claves permitidas**:

```
FISH_API_KEY, SEARXNG_URL, OLLAMA_URL, OLLAMA_MODEL,
JARVIS_FAST_MODEL, JARVIS_RESEARCH_MODEL,
JARVIS_WHISPER_MODEL, JARVIS_WHISPER_DEVICE, JARVIS_WHISPER_COMPUTE,
FISH_TTS_MODEL, FISH_TTS_VOICE_ID,
JARVIS_LANGUAGE, JARVIS_OLLAMA_TIMEOUT, JARVIS_OLLAMA_KEEP_ALIVE,
JARVIS_NUM_PREDICT, JARVIS_NUM_CTX,
JARVIS_AGENT_MODEL, JARVIS_AGENT_MAX_STEPS,
JARVIS_EMBED, JARVIS_EMBED_MODEL, JARVIS_MEMORY_MAX, JARVIS_MEMORY_RECALL,
JARVIS_TTS, JARVIS_TTS_VOICE, PIPER_VOICE, PIPER_BIN, ESPEAK_BIN,
JARVIS_SEARCH, TAVILY_API_KEY, BRAVE_API_KEY
```

Lo cargan `run_web.py` (servidor web) y `run_agent.py` (CLI del agente), de modo que ambos respetan el `.env`. Además, la CLI por voz lee directamente del entorno: `JARVIS_SAMPLE_RATE`, `JARVIS_MAX_RECORD_SECONDS`, `JARVIS_AUDIO_DEVICE`.

**No pongas claves en el frontend ni las imprimas.** `searxng/.env` lleva `SEARXNG_SECRET`. `.jarvis-profile.json` (perfil) y `.jarvis-memory.json` (recuerdos) son personales: se ignoran en git y se escriben con permisos `0600`.

Plantilla completa: [.env.example](.env.example).

## Perfil, memoria y secretos

- **Perfil**: el panel *Mi perfil* de la web guarda nombre, estudios, semestre, lenguajes, objetivos y preferencias en `.jarvis-profile.json` (escritura atómica, `0600`) y se inyecta en el system prompt. *Borrar todo* limpia solo ese archivo.
- **Memoria**: el agente guarda recuerdos en `.jarvis-memory.json` (`0600`, versión 2) con embeddings de Ollama (`nomic-embed-text`) o respaldo local de hashing si no hay modelo. Rechaza secretos (`password`, `api key`, `token`, …).
- **Agente**: no lee `.env`, `.env.example`, `.git`, `.venv`, `node_modules`, llaves, tokens ni logs; no tiene shell ni borrado.

## Verificación

```bash
python -m compileall -q jarvis run_web.py run_jarvis.py run_agent.py
node --check web/main.js          # o: cd web && npm run build
ruff check .                      # lint (config en pyproject.toml)
python -m unittest discover -s tests -v
curl -fsS http://127.0.0.1:8014/api/health
# Opcional, con el servidor corriendo:
# curl -s -X POST http://127.0.0.1:8014/api/chat -H 'Content-Type: application/json' \
#   -d '{"messages":[{"role":"user","content":"¿Cuánto es 17*24?"}]}'
```

CI (`.github/workflows/ci.yml`): Ubuntu, Python 3.10, Node 24 → `compileall`, `node --check`, `ruff check .` y `unittest` (instala `sympy` para las pruebas).

## Solución de problemas

| Síntoma | Causa / solución |
|---|---|
| `sounddevice` no encuentra PortAudio | Instala el paquete de audio del sistema (`libportaudio2` en Debian/Ubuntu) o el runtime en Windows |
| Transcripción falla / no hay `ffmpeg` | `ffmpeg` no está en el `PATH` del servidor; instálalo |
| `Falta Faster-Whisper o PyAV` | `pip install -r requirements.txt` dentro del `.venv` activo |
| El primer STT tarda mucho | Descarga del modelo `base`; usa `JARVIS_WHISPER_MODEL=tiny` para probar |
| «Ollama no pudo responder» / HTTP 404 | Modelo no descargado: `ollama pull <modelo>` (p. ej. `qwen3:0.6b`, `qwen3.5:4b`) |
| Timeout de Ollama | Sube `JARVIS_OLLAMA_TIMEOUT`, usa un modelo más rápido o desactiva investigación |
| «Búsqueda web no disponible: …» | SearXNG caído y sin claves: levanta SearXNG o agrega `TAVILY_API_KEY`/`BRAVE_API_KEY` en `.env` |
| «SearXNG HTTP 403» | `podman-compose up -d` en `searxng/` y revisa `settings.yml` (formato `json`) |
| `POST /api/speak` responde 500 | Falta `FISH_API_KEY` en `.env` (o usa voz local con `espeak-ng`/Piper) |
| La memoria no encuentra recuerdos | Descarga `nomic-embed-text` o deja `JARVIS_EMBED=auto` para el respaldo local |
| `npm run build` falla | Solo verifica `web/main.js`; revisa el error de sintaxis de Node |

## No es…

No es instalador, no es paquete `pip install .`, no es extensión, no es Docker, no usa `pyproject.toml` para instalarse (solo configura ruff/pytest/mypy), no tiene `CONTRIBUTING` ni garantía de Windows/macOS. La licencia es **MIT** (`LICENSE`).
