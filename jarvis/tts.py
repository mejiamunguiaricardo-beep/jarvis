import shutil
import subprocess


class Speaker:
    def __init__(self, engine="auto", piper_voice="", voice="es"):
        self.engine = engine
        self.piper_voice = piper_voice
        self.voice = voice

    def speak(self, text: str) -> None:
        print(f"JARVIS: {text}")
        engine = self.engine
        if engine == "auto":
            engine = "piper" if shutil.which("piper") and self.piper_voice else "espeak"
        if engine == "off":
            return
        if engine == "piper":
            if not shutil.which("piper") or not self.piper_voice:
                raise RuntimeError("Para Piper configura PIPER_VOICE con la ruta de un modelo .onnx.")
            subprocess.run(["piper", "--model", self.piper_voice], input=text,
                           text=True, check=True)
        elif engine == "espeak":
            command = shutil.which("espeak-ng") or shutil.which("espeak")
            if command:
                subprocess.run([command, "-v", self.voice, text], check=True)
            else:
                print("(Configura Piper o instala espeak-ng para oír la respuesta.)")
        else:
            raise ValueError(f"Motor TTS desconocido: {engine}")
