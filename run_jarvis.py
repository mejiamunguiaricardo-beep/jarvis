"""Run the Jarvis voice assistant from this checkout."""

from jarvis.app import main
from jarvis.envfile import load_local_env

if __name__ == "__main__":
    # Solo la identidad: cargar todo el .env cambiaría el motor de voz de la CLI.
    load_local_env(keys={"JARVIS_CREATOR"})
    main()
