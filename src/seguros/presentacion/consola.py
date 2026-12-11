import argparse
from pathlib import Path
from seguros.infraestructura.configuracion import cargar_configuracion
from seguros.aplicacion import casos_uso

def main(argv=None):
    parser=argparse.ArgumentParser(description="Simulacion de ruina en seguros")
    parser.add_argument("comando",choices=["validar-lcg","validar-distribuciones","ejecutar","monte-carlo","trayectorias","verificar-config","calibrar-de-vylder"])
    parser.add_argument("--config",type=Path,default=Path("config/dev.json"))
    parser.add_argument("--tipo",choices=["piloto", "oficial", "exploratoria"],default="piloto",
                        help="Etiqueta de la corrida, independiente del numero de replicas")
    parser.add_argument("--salida",type=Path,help="Por defecto resultados/<tipo>")
    parser.add_argument("--politica",choices=["fija", "variable"],default="fija",help="Politica para monte-carlo")
    parser.add_argument("--capital",type=float,help="Capital en USD para monte-carlo; por defecto primer capital de la malla")
    parser.add_argument("--objetivo-ruina",type=float,help="Objetivo de ruina ultima (horizonte infinito) para calibrar-de-vylder; por defecto umbral_ruina")
    parser.add_argument("--aplicar",action="store_true",help="Escribe coeficiente_a y exponente_b calibrados en --config")
    parser.add_argument("--escribir-en",type=Path,nargs="+",help="Rutas de configuracion donde escribir coeficiente_a y exponente_b")
    parser.add_argument("--comparar-barrido",type=Path,help="Ruta a barrido.json para comparar ruina ultima De Vylder vs ruina empirica de 5 anios")
    args=parser.parse_args(argv)
    salida = args.salida if args.salida is not None else Path("resultados") / args.tipo
    try:
        print(f"Operacion: {args.comando}; tipo: {args.tipo}")
        print(f"Configuracion: {args.config.resolve()}")
        c=cargar_configuracion(args.config)
        print(f"Replicas por escenario: {c['replicas']}; horizonte: {c['horizonte_anios']:g} años; semilla: {c['semilla_base']}")
        contexto = dict(configuracion=args.config, tipo_ejecucion=args.tipo)
        acciones={"validar-lcg":casos_uso.validar_lcg,"validar-distribuciones":casos_uso.validar_distribuciones,"ejecutar":casos_uso.ejecutar,"trayectorias":casos_uso.ejemplos}
        if args.comando in acciones:
            resultado = acciones[args.comando](c,salida,**contexto)
            if args.comando == "ejecutar":
                print(f"Escenarios: {len(resultado.resultados)}; replicas por escenario: {c['replicas']}")
                for politica, capital in resultado.capitales_optimos.get("por_politica", {}).items():
                    texto = "ninguno en la malla" if capital is None else f"{capital:g} USD"
                    print(f"Capital optimo puntual ({politica}): {texto}")
                print("Capital optimo conservador: pendiente en el modulo de analisis (ver docs/revision_ola4_ola5.md).")
                for r in resultado.resultados:
                    if not r.capitales_finales or not r.convergencia:
                        print(f"Datos opcionales incompletos: {r.politica_primas}, u={r.capital_inicial:g} USD")
            elif args.comando == "validar-lcg":
                for reporte in resultado:
                    for prueba in reporte:
                        print(f"{prueba.nombre}: p={prueba.p_valor:.6g}, alfa={prueba.alfa:g}; {prueba.decision}")
            elif args.comando == "validar-distribuciones":
                for nombre, reporte in resultado.items():
                    print(f"{nombre}: n={reporte['n']}, media muestral={reporte['media_muestral']:.6g}, teorica={reporte['media_teorica']:.6g}")
                print("Limitacion conocida: el error de varianza reportado usa una aproximacion normal; ver revision tecnica.")
            else:
                print(f"Trayectorias generadas: {len(resultado)}; umbral de ruina: 0 USD")
            print(f"Salida: {salida.resolve()}")
        elif args.comando == "monte-carlo":
            resultado = casos_uso.ejecutar_monte_carlo(
                c,salida,args.politica,args.capital,**contexto,
            )
            print(f"Monte Carlo {resultado.politica_primas}: u={resultado.capital_inicial:g} USD, "
                  f"ruinas={resultado.cantidad_ruinas}/{resultado.replicas}, p={resultado.probabilidad_ruina:.6g}, "
                  f"Wilson=[{resultado.ic_inferior:.6g}, {resultado.ic_superior:.6g}]")
            print(f"Salida: {salida.resolve()}")
        elif args.comando == "calibrar-de-vylder":
            rutas_escritura = list(args.escribir_en or [])
            if args.aplicar and args.config not in rutas_escritura:
                rutas_escritura.insert(0, args.config)
            resultado = casos_uso.calibrar_de_vylder(
                c,
                salida,
                objetivo_ruina=args.objetivo_ruina,
                rutas_escritura=rutas_escritura,
                barrido_path=args.comparar_barrido,
                **contexto,
            )
            dv = resultado.parametros_de_vylder
            print(f"De Vylder (ruina ultima, horizonte infinito): objetivo={resultado.objetivo_ruina_ultima:g}, "
                  f"lambda_eq={dv.tasa_equivalente:.6g}, beta_eq={dv.beta_equivalente:.6g}")
            print(f"Ajuste potencial rho(u)=A*u^B: A={resultado.coeficiente_a:.6f}, B={resultado.exponente_b:.6f}, "
                  f"R2_log={resultado.r2_log:.6f}, U_sat={resultado.capital_saturacion:.2f} USD")
            if resultado.capitales_con_recargo_teorico_mayor_a_1:
                lista = ", ".join(f"{u:g}" for u in resultado.capitales_con_recargo_teorico_mayor_a_1)
                print(f"Recargo teorico > 1 (conservado en el ajuste, limitado a 1 en P_j): u = {lista} USD")
            for p in resultado.puntos:
                marca = " [teorico>1]" if p.supera_limite_teorico else ""
                print(f"  u={p.capital:8.0f} USD | rho_DV={p.recargo_teorico:.4f} | A*u^B={p.recargo_ajustado:.4f} | "
                      f"aplicado={p.recargo_aplicado:.4f} | psi_DV(inf)={p.probabilidad_ruina_ultima_aplicada:.4f}{marca}")
            print("Nota: el ajuste A*u^B es aproximado (no garantiza exactamente el objetivo en cada capital) "
                  "y psi_DV corresponde a ruina ultima, distinta de la ruina empirica a 5 anios.")
            if rutas_escritura:
                print("Configuraciones actualizadas: " + ", ".join(str(r.resolve()) for r in rutas_escritura))
            else:
                print("Modo solo lectura: no se modificaron archivos de configuracion (usa --aplicar o --escribir-en).")
            print(f"Salida: {salida.resolve()}")
        else:
            print("Configuracion valida; no se ha ejecutado una simulacion.")
        print("OK:",args.comando)
    except (ImportError,AttributeError) as exc:
        parser.exit(2,f"Integracion pendiente o contrato incompatible: {exc}\n")
    except (ValueError,OSError) as exc:
        parser.exit(2,f"Error: {exc}\n")
    except RuntimeError as exc:
        from seguros.experimentacion.barrido import ErrorPresupuestoAgotado
        if not isinstance(exc, ErrorPresupuestoAgotado):
            raise
        parser.exit(2,f"Presupuesto de uniformes agotado: {exc}\n")
