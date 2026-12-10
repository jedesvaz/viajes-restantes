"""Motor de inferencia difusa (Mamdani) para el riesgo mecánico de una unidad.

Entradas (todas numéricas):
    desgaste   : km desde el último servicio / intervalo de servicio (0 a 3)
    severidad  : severidad de síntomas y códigos de falla (0 a 10)
    exigencia  : exigencia de la ruta según terreno y carga (0 a 10)

Salida:
    riesgo     : riesgo mecánico (0 a 100)

Inferencia: AND = mínimo, agregación = máximo, defuzzificación por centroide.
"""

import numpy as np

from motor.pertenencia import trapecio, triangulo

# ---------------------------------------------------------------------------
# Conjuntos difusos de cada variable.
# Cada conjunto es (función, parámetros). Están en un solo lugar para poder
# calibrarlos sin tocar la lógica.
# ---------------------------------------------------------------------------
CONJUNTOS = {
    "desgaste": {
        "dentro": (trapecio, (0.0, 0.0, 0.6, 0.9)),
        "proximo": (triangulo, (0.7, 1.0, 1.3)),
        "vencido": (trapecio, (1.1, 1.4, 1.8, 2.3)),
        "muy_vencido": (trapecio, (1.8, 2.3, 3.0, 3.0)),
    },
    "severidad": {
        "leve": (trapecio, (0.0, 0.0, 2.0, 4.0)),
        "moderada": (triangulo, (2.0, 5.0, 8.0)),
        "severa": (trapecio, (6.0, 8.0, 10.0, 10.0)),
    },
    "exigencia": {
        "baja": (trapecio, (0.0, 0.0, 2.0, 4.5)),
        "media": (triangulo, (3.0, 5.0, 7.0)),
        "alta": (trapecio, (5.5, 8.0, 10.0, 10.0)),
    },
    "riesgo": {
        "bajo": (trapecio, (0.0, 0.0, 20.0, 40.0)),
        "medio": (triangulo, (25.0, 45.0, 65.0)),
        "alto": (triangulo, (50.0, 70.0, 85.0)),
        "critico": (trapecio, (75.0, 90.0, 100.0, 100.0)),
    },
}

LIMITES = {"desgaste": (0.0, 3.0), "severidad": (0.0, 10.0), "exigencia": (0.0, 10.0)}

UNIVERSO_RIESGO = np.linspace(0.0, 100.0, 401)

# ---------------------------------------------------------------------------
# Base de reglas. Cada regla: (condiciones, consecuente, texto legible).
# Las condiciones se combinan con AND. Una condición omitida significa
# "cualquier valor" de esa variable.
# ---------------------------------------------------------------------------
REGLAS = [
    ({"severidad": "severa", "exigencia": "alta"}, "critico",
     "Síntomas severos en una ruta de alta exigencia"),
    ({"severidad": "severa", "desgaste": "vencido"}, "critico",
     "Síntomas severos con el servicio vencido"),
    ({"severidad": "severa", "desgaste": "muy_vencido"}, "critico",
     "Síntomas severos con el servicio muy vencido"),
    ({"severidad": "severa", "exigencia": "media"}, "alto",
     "Síntomas severos en una ruta de exigencia media"),
    ({"severidad": "severa", "exigencia": "baja"}, "alto",
     "Síntomas severos, aun en ruta de baja exigencia"),
    ({"severidad": "moderada", "desgaste": "vencido"}, "alto",
     "Síntomas moderados con el servicio vencido"),
    ({"severidad": "moderada", "desgaste": "muy_vencido"}, "critico",
     "Síntomas moderados con el servicio muy vencido"),
    ({"severidad": "moderada", "exigencia": "alta"}, "alto",
     "Síntomas moderados en una ruta de alta exigencia"),
    ({"severidad": "moderada", "desgaste": "proximo"}, "medio",
     "Síntomas moderados con el servicio próximo"),
    ({"severidad": "moderada", "desgaste": "dentro"}, "medio",
     "Síntomas moderados con el servicio al día"),
    ({"severidad": "leve", "desgaste": "vencido", "exigencia": "alta"}, "alto",
     "Servicio vencido en una ruta de alta exigencia"),
    ({"severidad": "leve", "desgaste": "vencido"}, "medio",
     "Servicio vencido sin síntomas relevantes"),
    ({"severidad": "leve", "desgaste": "muy_vencido"}, "alto",
     "Servicio muy vencido, aunque sin síntomas relevantes"),
    ({"severidad": "leve", "desgaste": "muy_vencido", "exigencia": "alta"}, "critico",
     "Servicio muy vencido en una ruta de alta exigencia"),
    ({"severidad": "leve", "desgaste": "proximo"}, "bajo",
     "Servicio próximo sin síntomas relevantes"),
    ({"severidad": "leve", "desgaste": "dentro"}, "bajo",
     "Servicio al día y sin síntomas relevantes"),
]


def _grado(variable, conjunto, valor):
    funcion, parametros = CONJUNTOS[variable][conjunto]
    return float(funcion(valor, *parametros))


def fuzzificar(desgaste, severidad, exigencia):
    """Regresa el grado de pertenencia de cada entrada a cada conjunto."""
    entradas = {"desgaste": desgaste, "severidad": severidad, "exigencia": exigencia}
    resultado = {}
    for variable, valor in entradas.items():
        minimo, maximo = LIMITES[variable]
        valor = min(max(valor, minimo), maximo)
        resultado[variable] = {
            conjunto: _grado(variable, conjunto, valor) for conjunto in CONJUNTOS[variable]
        }
    return resultado


def evaluar_riesgo(desgaste, severidad, exigencia):
    """Calcula el riesgo mecánico (0 a 100) y la regla que más pesó.

    Regresa un diccionario con:
        riesgo         : valor defuzzificado
        regla_dominante: texto de la regla con mayor activación
        activaciones   : lista de (texto, consecuente, activación) ordenada
    """
    grados = fuzzificar(desgaste, severidad, exigencia)

    agregada = np.zeros_like(UNIVERSO_RIESGO)
    activaciones = []
    for condiciones, consecuente, texto in REGLAS:
        activacion = min(grados[variable][conjunto] for variable, conjunto in condiciones.items())
        if activacion <= 0.0:
            continue
        activaciones.append((texto, consecuente, activacion))
        funcion, parametros = CONJUNTOS["riesgo"][consecuente]
        recortada = np.minimum(activacion, funcion(UNIVERSO_RIESGO, *parametros))
        agregada = np.maximum(agregada, recortada)

    activaciones.sort(key=lambda item: item[2], reverse=True)

    if agregada.sum() == 0.0:
        # Ninguna regla se activó: no debería pasar con la base actual,
        # pero si pasa, se reporta riesgo neutro en vez de fallar.
        return {"riesgo": 50.0, "regla_dominante": "Sin reglas activas", "activaciones": []}

    riesgo = float((UNIVERSO_RIESGO * agregada).sum() / agregada.sum())
    return {
        "riesgo": round(riesgo, 1),
        "regla_dominante": activaciones[0][0],
        "activaciones": activaciones,
    }