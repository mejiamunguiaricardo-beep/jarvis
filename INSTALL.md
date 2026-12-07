# Guía de instalación de Jarvis

**Jarvis MK 2** es una app **local-first** en Python. No hay instalador `.exe/.msi`, no es extensión, no es `pip install .`. Se **clona**, se crea `.venv`, se instala `requirements.txt`, se configura `.env`, y se abre **`http://127.0.0.1:8014`**. (`pyproject.toml` solo configura herramientas de desarrollo: ruff, pytest y mypy.) 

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
- **Voz web JARVIS de Iron Man:** **Fish Audio** + `FISH_API_KEY` (`JARVIS_TTS=auto`; **consume créditos**; no frontend; no imprimir). 
- **Voz web local de respaldo:** **Piper** (`piper-tts`) o **espeak-ng**; devuelve WAV y **no requiere API key**. `JARVIS_TTS=local` la fuerza. 
- **SearXNG** opcional para **Modo investigación/Crear documento**. 

### Modelos Ollama
```bash
ollama pull qwen3:0.6b          # web normal por defecto (JARVIS_FAST_MODEL)
ollama pull qwen3.5:4b          # web investigación + agente (JARVIS_RESEARCH_MODEL/JARVIS_AGENT_MODEL)
ollama pull nomic-embed-text    # memoria con embeddings (opcional pero recomendado)
ollama pull llama3.2:3b         # CLI run_jarvis.py (OLLAMA_MODEL)
# opcional si se prefiere: ollama pull qwen3.5:2b  y JARVIS_FAST_MODEL=qwen3.5:2b
ollama serve                    # o app Ollama
```
`OLLAMA_URL` web `http://127.0.0.1:11434`, CLI `http://localhost:11434`. 

### Paquetes
`requirements.txt`: `numpy`, `sounddevice`, `faster-whisper`, **`av<19`**. Python `pip install -r requirements.txt`. `sounddevice` no encuentra PortAudio → paquete del sistema / runtime Windows. `faster-whisper` **descarga `base` la primera vez**. `ffmpeg`. 
`requirements-voice.txt`: **`piper-tts>=1.9`** (voz local opcional). `requirements-dev.txt`: `ruff`, `pytest`, `mypy` (desarrollo). 

### Voz local con Piper
```bash
.venv/bin/pip install -r requirements-voice.txt
mkdir -p ~/.local/share/jarvis/piper/voices
# Descarga una voz en español (ejemplo) desde rhasspy/piper-voices:
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json
mv es_ES-davefx-medium.onnx* ~/.local/share/jarvis/piper/voices/
```
Jarvis detecta la voz automáticamente; también puedes fijar `PIPER_VOICE=/ruta/voz.onnx`. La web usa **Fish Audio (voz JARVIS de Iron Man)** si hay `FISH_API_KEY`; si no, cae a Piper y luego a **espeak-ng**. `JARVIS_TTS=local` fuerza la voz local. 

---

## Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git ffmpeg curl bash espeak-ng
# Ollama: https://ollama.com  → ollama --version ; ollama serve
ollama pull qwen3:0.6b && ollama pull qwen3.5:4b && ollama pull nomic-embed-text && ollama pull llama3.2:3b

git clone https://github.com/mejiamunguiaricardo-beep/jarvis.git
cd jarvis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-voice.txt   # voz local Piper (opcional)
# node --check web/main.js ; npm run build (en web/, si quieres verificar)

cp -n .env.example .env 2>/dev/null || true   # editar .env; NUNCA commitear
# .env (local):
# JARVIS_LANGUAGE=es
# JARVIS_OLLAMA_TIMEOUT=240
# JARVIS_OLLAMA_KEEP_ALIVE=5m
# JARVIS_FAST_MODEL=qwen3:0.6b
# JARVIS_RESEARCH_MODEL=qwen3.5:4b
# JARVIS_AGENT_MODEL=qwen3.5:4b
# JARVIS_EMBED_MODEL=nomic-embed-text
# JARVIS_TTS=auto            # auto = Fish (Iron Man) si hay clave; si no, local
# PIPER_VOICE=               # vacío = busca en ~/.local/share/jarvis/piper/voices/
# OLLAMA_URL=http://127.0.0.1:11434
# FISH_API_KEY=...          # voz JARVIS de Iron Man; consume créditos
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

## Respuesta directa (preguntas rápidas)

Activa **Respuesta directa** en la sección Herramientas (o envía `"brief": true` a `/api/chat`). Jarvis responde solo el dato exacto, en una línea, sin contexto ni explicaciones, usando el modelo de investigación (`JARVIS_RESEARCH_MODEL`, por defecto 4B) para mayor precisión. Ejemplo: «¿Cuándo se descubrió América?» → «12 de octubre de 1492». Las cuentas (`17 × 24`, `15% de 200`, `√144`, `2^10`) se resuelven con la **calculadora local** `jarvis/calc.py`, sin modelo y sin errores de redondeo. No se combina con **Crear documento**; con **Investigación web** mantiene los enlaces de las fuentes, pero sin explicación.

## Cálculo diferencial (SymPy)

Jarvis resuelve cálculo con **SymPy** local (`jarvis/calculus.py`), sin depender del modelo y sin inventar resultados. Responde en español con el resultado exacto y los pasos:

| Pregunta | Resultado |
|---|---|
| «Derivada de x^3 - 3x^2 + 2x» | `3x^2 - 6x + 2` |
| «Derivada de x·ln(x)» | `ln(x) + 1` |
| «Segunda derivada de sen(x)» | `-sen(x)` |
| «Derivada parcial de x^2·y respecto a y» | `x^2` |
| «Derivada implícita de x^2+y^2=25» | `dy/dx = -x/y` |
| «Límite de sen(x)/x cuando x→0» | `1` |
| «Recta tangente a x^2 en x=3» | `y = 6x - 9` |
| «Recta normal a x^2 en x=3» | `y = 19/2 - x/6` |
| «Puntos críticos de x^2 - 4x + 3» | `x = 2 (mínimo)` |
| «Serie de Taylor de e^x en x=0 hasta orden 4» | `1 + x + x^2/2 + x^3/6 + x^4/24` |
| «Serie de Maclaurin de sen(x) hasta orden 5» | `x - x^3/6 + x^5/120` |
| «Resuelve x^2 - 4 = 0» | `{-2, 2}` |
| «Integra 2x» | `x^2 + C` |
| «Gradiente de x^2 + y^2» | `(2x, 2y)` |
| «Resuelve y'' + y = 0» | `y(x) = C1·sen(x) + C2·cos(x)` |
| «Derivada por definición de x^2» | `2x` |
| «Puntos de inflexión de x^3 - 3x» | `x = 0 (inflexión)` |
| «Asíntotas de (x^2+1)/(x-1)» | `x = 1; y = x + 1` |
| «Analiza la función x^3 - 3x» | crece/decrece, concavidad, críticos e inflexión |

Soporta derivadas de orden superior, regla de la cadena, producto, cociente, trigonométricas, exponenciales, logaritmos, límites laterales y al infinito, L'Hôpital, ecuaciones, factorización, expansión, evaluación, gradiente, ecuaciones diferenciales ordinarias (EDO) con condiciones iniciales, derivada por definición, puntos de inflexión, asíntotas, rectas tangentes/normales, series de Taylor/Maclaurin y análisis de monotonía/concavidad. El motor está limitado a expresiones de 500 caracteres y orden máximo 10 para evitar bloqueos. En **Respuesta directa** devuelve solo el resultado; sin ese modo, muestra los pasos. Si SymPy no está instalado, `pip install -r requirements.txt`.

## Voz (JARVIS de Iron Man + respaldo local)

- **Web:** micrófono + `ffmpeg` para STT; `POST /api/speak` usa **Fish Audio** (voz JARVIS de Iron Man) si hay `FISH_API_KEY`, y devuelve **MP3**. Si no hay clave o Fish falla, usa **Piper** (`PIPER_VOICE`/`PIPER_BIN`) o **espeak-ng** y devuelve **WAV**. `JARVIS_TTS=auto|fish|local|piper|espeak|off`. Fish **consume créditos**; `local` evita la nube. 
- **CLI:** `python run_jarvis.py`, Enter/Enter, `salir`. La CLI usa voz local (Piper/espeak) con `JARVIS_TTS`, `PIPER_VOICE`, `JARVIS_TTS_VOICE`, `JARVIS_LANGUAGE`; reproduce el WAV con `sounddevice`/`ffplay`/`aplay`. 

## Configuración `.env`

`load_local_env()` lee `.env`, `setdefault`, `strip("\"'")`, **solo claves permitidas**, **no commitear**. 
`FISH_API_KEY`, `SEARXNG_URL`, `OLLAMA_URL`, `OLLAMA_MODEL`, `JARVIS_FAST_MODEL`, `JARVIS_RESEARCH_MODEL`, `JARVIS_WHISPER_MODEL`, `JARVIS_WHISPER_DEVICE`, `JARVIS_WHISPER_COMPUTE`, `FISH_TTS_MODEL`, `FISH_TTS_VOICE_ID`, `JARVIS_LANGUAGE`, `JARVIS_OLLAMA_TIMEOUT`, `JARVIS_OLLAMA_KEEP_ALIVE`, `JARVIS_NUM_PREDICT`, `JARVIS_NUM_CTX`, `JARVIS_AGENT_MODEL`, `JARVIS_AGENT_MAX_STEPS`, `JARVIS_EMBED_MODEL`, `JARVIS_EMBED`, `JARVIS_MEMORY_MAX`, `JARVIS_MEMORY_RECALL`, `JARVIS_TTS`, `JARVIS_TTS_VOICE`, `PIPER_VOICE`, `PIPER_BIN`, `ESPEAK_BIN`. 
**No** en frontend. `searxng/.env` `SEARXNG_SECRET`. `.jarvis-profile.json` y `.jarvis-memory.json` personales. 

## Jarvis Agente (opcional)

- `python run_agent.py "tu petición"`.
- `POST http://127.0.0.1:8014/api/agent` `{"question":"...","messages":[],"max_steps":6}`.
- Ollama + modelo agente `JARVIS_AGENT_MODEL` (def `qwen3.5:4b`)/`JARVIS_RESEARCH_MODEL`.
- Tools seguras `list_files`,`read_file`,`search_text`,`web_search`(SearXNG),`search_memory`,`write_memory`. **No shell, no delete, no write project, no secrets.** `.jarvis-memory.json` (0600).
- **Memoria con embeddings:** `JARVIS_EMBED_MODEL=nomic-embed-text`; si Ollama no puede, usa embeddings locales de palabras/trigramas. Recall automático `JARVIS_MEMORY_RECALL=3`; `JARVIS_MEMORY_MAX=500`.
- No garantiza `tool_calls` en todos los modelos Ollama; **probado con `qwen3.5:4b`** (`search_memory`).

## Verificación

```bash
python -m compileall -q jarvis run_web.py run_jarvis.py run_agent.py
python -m unittest discover -s tests -v      # o: python -m pytest -q
node --check web/main.js                     # o cd web && npm run build
ruff check .                                 # requiere requirements-dev.txt
mypy                                         # opcional
curl -fsS http://127.0.0.1:8014/api/health
# POST /api/chat ...
```
CI `.github/workflows/ci.yml` (`compileall`, `node --check`, `ruff`, `unittest`). 

## No es…

No instalador, no CLI instalable (`pip install .`), no `Docker`, no `CONTRIBUTING`... no garantía Windows/macOS. `pyproject.toml` solo ajusta ruff/pytest/mypy. 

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

`num_predict` bajo. Ajustar `.env`: `JARVIS_NUM_PREDICT=1024` (def 1024), `JARVIS_NUM_CTX=8192`; reiniciar. `document_mode` `2200`, `document_request` `1200`, investigación `max(640,JARVIS_NUM_PREDICT)`. El chat normal usa **streaming** (`POST /api/chat-stream`); investigación/documento usan `/api/chat` sin streaming.
