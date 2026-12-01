"""Modulo de aleatoriedad: LCG Park & Miller, subflujos y validacion."""
from seguros.aleatoriedad.generador import GeneradorAleatorio
from seguros.aleatoriedad.lcg import (
    MULTIPLICADOR,
    MODULO,
    PERIODO,
    LCG,
    salto_adelante,
    validar_semilla,
)
from seguros.aleatoriedad.semillas import (
    GeneradorSubflujo,
    PresupuestoSemillas,
    crear_subflujo,
    semilla_subflujo,
)
from seguros.aleatoriedad.validacion import (
    ResultadoPrueba,
    prueba_chi_cuadrado,
    prueba_corridas,
    prueba_kolmogorov_smirnov,
    validar_lcg,
)

__all__ = [
    "MULTIPLICADOR",
    "MODULO",
    "PERIODO",
    "GeneradorAleatorio",
    "GeneradorSubflujo",
    "LCG",
    "PresupuestoSemillas",
    "ResultadoPrueba",
    "crear_subflujo",
    "prueba_chi_cuadrado",
    "prueba_corridas",
    "prueba_kolmogorov_smirnov",
    "salto_adelante",
    "semilla_subflujo",
    "validar_lcg",
    "validar_semilla",
]
