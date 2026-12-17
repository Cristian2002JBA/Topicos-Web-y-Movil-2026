"""Ejecuta las 5 actividades de analisis del dataset en secuencia."""

from pathlib import Path
import subprocess
import sys

SCRIPTS = [f"actividad_{i}.py" for i in range(1, 6)]


def main():
    carpeta = Path(__file__).resolve().parent
    for script in SCRIPTS:
        res = subprocess.run([sys.executable, str(carpeta / script)], cwd=carpeta)
        if res.returncode != 0:
            sys.exit(res.returncode)
    print("\nSuite completa verificada sin errores.")


if __name__ == "__main__":
    main()
