"""Reglas duras de seguridad.

Se evalúan ANTES del motor difuso. Si una regla se activa para una ruta, esa
ruta queda bloqueada (0 viajes) y ningún cálculo posterior puede cambiarlo.
La lógica difusa resuelve las zonas grises; estas reglas cubren lo innegociable.
"""

from motor.parametros import SINTOMAS, SISTEMAS

PESO_SINTOMA_ACTIVO = 6  # desde este peso, un síntoma se considera activo y relevante


def _es_seguridad(sistema):
    return sistema is not None and SISTEMAS[sistema]["seguridad"]


def evaluar_reglas_duras(unidad, ruta):
    """Regresa el motivo del bloqueo de la ruta, o None si no aplica ninguna regla.

    Reglas:
      R1. Código de falla CRÍTICO en un sistema de seguridad: bloquea todas las rutas.
      R2. Síntoma activo en un sistema de seguridad: bloquea la sierra, donde
          una falla de frenos o dirección en descenso no tiene margen.
    """
    sistema_codigo = unidad.get("codigo_sistema")
    if _es_seguridad(sistema_codigo) and unidad.get("codigo_severidad") == "Crítica":
        return f"R1: código crítico en {sistema_codigo.lower()}, sistema de seguridad"

    if ruta == "Sierra":
        for sintoma in unidad.get("sintomas", []):
            datos = SINTOMAS[sintoma]
            if _es_seguridad(datos["sistema"]) and datos["peso"] >= PESO_SINTOMA_ACTIVO:
                return f"R2: {sintoma.lower()} ({datos['sistema'].lower()}) en ruta de sierra"

    return None