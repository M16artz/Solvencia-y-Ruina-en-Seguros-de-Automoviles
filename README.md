# Simulación Monte Carlo de ruina en seguros

Python 3.11+. Base para sprint de dos días. Parámetros propuestos en docs/decisiones_h0.md.

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
python main.py verificar-config
python -m pytest -q
```

Después de integrar los módulos de los compañeros:

```sh
python main.py validar-lcg --config config/dev.json
python main.py validar-distribuciones --config config/dev.json
python main.py trayectorias --config config/dev.json
python main.py ejecutar --config config/dev.json --salida resultados/piloto
python main.py ejecutar --config config/oficial.json --salida resultados/oficial
```

La prueba fake verifica la infraestructura; la prueba real se omite mientras falte el módulo de barrido. En la entrega final ninguna prueba real debe omitirse. Revisar los contratos adicionales con el equipo. No se crean ramas ni se publica automáticamente en Git.
