#!/usr/bin/env bash
set -u

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
URL="http://127.0.0.1:8014"
LOG_FILE="$PROJECT_DIR/.jarvis-web.log"

if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  if command -v ollama >/dev/null 2>&1; then
    nohup ollama serve >"$PROJECT_DIR/.ollama-web.log" 2>&1 </dev/null &
    for _ in {1..30}; do
      if curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
        break
      fi
      sleep 0.2
    done
  fi
fi

if command -v docker >/dev/null 2>&1 && docker container inspect jarvis-kokoro >/dev/null 2>&1; then
  docker start jarvis-kokoro >/dev/null 2>&1 || true
fi

if command -v podman-compose >/dev/null 2>&1 && ! curl -fsS "http://127.0.0.1:8080/search?q=jarvis&format=json" >/dev/null 2>&1; then
  if [[ -f "$PROJECT_DIR/searxng/.env" ]]; then
    echo "Iniciando SearXNG para el modo investigación…"
    (cd "$PROJECT_DIR/searxng" && podman-compose up -d)
  fi
fi

if ! curl -fsS "http://127.0.0.1:11434/api/tags" >/dev/null 2>&1; then
  echo "Ollama no está iniciado. Abre Ollama y vuelve a ejecutar este lanzador."
  exit 1
fi

if ! curl -fsS "$URL/api/health" >/dev/null 2>&1; then
  PYTHON="$PROJECT_DIR/.venv/bin/python"
  [[ -x "$PYTHON" ]] || PYTHON="$(command -v python3 || command -v python)"
  nohup env PYTHONUNBUFFERED=1 "$PYTHON" "$PROJECT_DIR/run_web.py" >"$LOG_FILE" 2>&1 </dev/null &

  for _ in {1..30}; do
    if curl -fsS "$URL/api/health" >/dev/null 2>&1; then
      break
    fi
    sleep 0.2
  done
fi

if ! curl -fsS "$URL/api/health" >/dev/null 2>&1; then
  echo "Jarvis no pudo iniciar. Revisa el registro: $LOG_FILE"
  exit 1
fi

if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 &
fi
echo "Jarvis está abierto en $URL"
