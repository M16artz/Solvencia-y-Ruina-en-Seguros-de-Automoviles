import argparse
from pathlib import Path
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.aplicacion import casos_uso

def main():
    parser=argparse.ArgumentParser(description="Simulacion de ruina en seguros")
    parser.add_argument("comando",choices=["validar-lcg","validar-distribuciones","ejecutar","trayectorias","verificar-config"])
    parser.add_argument("--config",default="config/dev.json")
    parser.add_argument("--salida",type=Path,default=Path("resultados"))
    args=parser.parse_args()
    try:
        c=cargar_configuracion(args.config)
        acciones={"validar-lcg":casos_uso.validar_lcg,"validar-distribuciones":casos_uso.validar_distribuciones,"ejecutar":casos_uso.ejecutar,"trayectorias":casos_uso.ejemplos}
        if args.comando in acciones: acciones[args.comando](c,args.salida)
        print("OK:",args.comando)
    except (ImportError,AttributeError) as exc:
        parser.exit(2,f"Integracion pendiente o contrato incompatible: {exc}\n")
    except (ValueError,OSError) as exc:
        parser.exit(2,f"Error: {exc}\n")
