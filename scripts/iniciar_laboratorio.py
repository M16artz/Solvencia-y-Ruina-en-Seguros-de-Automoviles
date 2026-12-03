"""Arranque local portable; usa el intérprete activo y procesos propios."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description="Inicia ACTUARIA LAB localmente. Ctrl+C detiene ambos procesos.")
    parser.add_argument("--presentacion", action="store_true", help="Sirve frontend/dist desde FastAPI en http://127.0.0.1:8000; requiere npm run build.")
    args = parser.parse_args()
    if args.presentacion and not (RAIZ / "frontend/dist/index.html").is_file():
        parser.error("Falta frontend/dist/index.html. Ejecuta cd frontend y npm run build.")
    procesos = []
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        backend = [sys.executable, "-m", "uvicorn", "seguros.presentacion.api.app:app", "--app-dir", "src", "--host", "127.0.0.1", "--port", "8000"]
        procesos.append(subprocess.Popen(backend, cwd=RAIZ, creationflags=flags, start_new_session=os.name != "nt"))
        if not args.presentacion:
            node = shutil.which("node")
            vite = RAIZ / "frontend/node_modules/vite/bin/vite.js"
            if not node or not vite.is_file():
                parser.error("Falta Node.js o Vite. Instala Node.js compatible y ejecuta npm ci en frontend.")
            procesos.append(subprocess.Popen([node, str(vite), "--host", "127.0.0.1"], cwd=RAIZ / "frontend", creationflags=flags, start_new_session=os.name != "nt"))
        print("ACTUARIA LAB: http://127.0.0.1:" + ("8000" if args.presentacion else "5173"), flush=True)
        print("Abre la dirección y activa Presentación. Ctrl+C detiene los servidores.", flush=True)
        while all(p.poll() is None for p in procesos):
            time.sleep(0.2)
        return next((p.returncode for p in procesos if p.returncode), 1)
    except KeyboardInterrupt:
        return 0
    finally:
        for proceso in reversed(procesos):
            if proceso.poll() is None:
                if os.name == "nt":
                    # Solo el árbol del proceso que este lanzador creó y aún posee.
                    subprocess.run(["taskkill.exe", "/PID", str(proceso.pid), "/T", "/F"], capture_output=True, timeout=10, creationflags=flags)
                else:
                    os.killpg(proceso.pid, signal.SIGTERM)
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait()

if __name__ == "__main__":
    raise SystemExit(main())
