"""Distribuciones de tiempos entre siniestros y severidades.

Katheryn Contento: transforma los uniformes del LCG de Juan en variables
Exponencial (tiempos) y Gamma (montos) sin usar ``random`` ni
``numpy.random``.
"""
from seguros.distribuciones.distribucion import Distribucion
from seguros.distribuciones.exponencial import DistribucionExponencial
from seguros.distribuciones.gamma import DistribucionGamma
from seguros.distribuciones.validacion import validar_distribucion

__all__ = [
    "Distribucion",
    "DistribucionExponencial",
    "DistribucionGamma",
    "validar_distribucion",
]
