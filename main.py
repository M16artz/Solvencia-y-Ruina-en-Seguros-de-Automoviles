import sys
from pathlib import Path

# Permite ejecutar el checkout sin instalarlo en modo editable.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from seguros.presentacion.consola import main
if __name__ == "__main__":
    main()
