"""CLI: Jarvis Agente. `python run_agent.py "pregunta"`."""
import json
import sys

from jarvis.agent import run_agent
from jarvis.envfile import load_local_env


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("Uso: python run_agent.py \"tu petición\"")
        return 2
    load_local_env()
    question = " ".join(argv).strip()
    try:
        result = run_agent(question)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
