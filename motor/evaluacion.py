"""Evaluación completa de una unidad: matriz de viajes, veredicto, urgencia y
análisis de datos faltantes.

Política para datos faltantes: se evalúa con el PEOR caso (conservador) y,
por cada dato desconocido, se repite la evaluación con su mejor valor. Si el
veredicto o la urgencia cambian, el dato es decisivo.
"""

from motor.parametros import (
    MAX_VIAJES,
    TIPOS_RUTA,
    TIPOS_UNIDAD,
    VIAJES_MINIMOS_MANTENER,
)
from motor.simulacion import simular_ruta

_intervalos = sorted(TIPOS_UNIDAD, key=lambda t: TIPOS_UNIDAD[t]["intervalo_km"])

# Para cada campo opcional: (peor valor, mejor valor, por qué importa).
CAMPOS_OPCIONALES = {
    "tipo_unidad": (_intervalos[0], _intervalos[-1],
                    "Define el intervalo de servicio y, con él, qué tan vencida está la unidad"),
    "codigo_severidad": ("Crítica", "Informativa",
                         "Un código crítico en un sistema de seguridad bloquea todas las rutas"),
    "carga_pct": (100.0, 0.0, "La carga aumenta la exigencia de cada viaje"),
    "ruta_habitual": ("Sierra", "Urbana", "Determina cuántos viajes le quedan en su operación normal"),
    "viajes_semana": (14.0, 1.0, "Convierte los viajes restantes en días"),
}

ETIQUETAS = {
    "tipo_unidad": "Tipo de unidad",
    "codigo_severidad": "Severidad del código de falla",
    "carga_pct": "Carga habitual (%)",
    "ruta_habitual": "Ruta habitual",
    "viajes_semana": "Viajes por semana",
}


def datos_faltantes(unidad):
    """Campos opcionales que vienen vacíos. La severidad del código solo falta
    si hay un código registrado."""
    faltantes = []
    for campo in CAMPOS_OPCIONALES:
        if campo == "codigo_severidad" and not unidad.get("codigo_sistema"):
            continue
        if unidad.get(campo) is None:
            faltantes.append(campo)
    return faltantes


def _completar(unidad, valores):
    completa = dict(unidad)
    completa.update(valores)
    return completa


def _veredicto(matriz, desgaste_vencido):
    viajes = [fila["viajes"] for fila in matriz]
    if all(v == 0 for v in viajes):
        return "Intervenir"
    if min(viajes) < VIAJES_MINIMOS_MANTENER or desgaste_vencido:
        return "Revisar"
    return "Mantener"


def _urgencia(veredicto, viajes_ruta_habitual, viajes_semana):
    """Traduce los viajes restantes en su ruta habitual a una urgencia en días."""
    if veredicto == "Intervenir" or viajes_ruta_habitual == 0:
        return "Inmediata", "No debe salir a su ruta habitual"
    dias = viajes_ruta_habitual / viajes_semana * 7
    if viajes_ruta_habitual >= MAX_VIAJES:
        texto = f"Más de {MAX_VIAJES} viajes en su ruta habitual"
    else:
        texto = f"{viajes_ruta_habitual} viajes en su ruta habitual (unos {dias:.0f} días)"
    if dias < 7:
        return "Alta", texto
    if dias < 28 or veredicto == "Revisar":
        return "Media", texto
    return "Baja", texto


def _evaluar_completa(unidad):
    matriz = [simular_ruta(unidad, ruta) for ruta in TIPOS_RUTA]
    intervalo = TIPOS_UNIDAD[unidad["tipo_unidad"]]["intervalo_km"]
    desgaste_vencido = unidad["km_desde_servicio"] >= intervalo
    veredicto = _veredicto(matriz, desgaste_vencido)
    habitual = next(f for f in matriz if f["ruta"] == unidad["ruta_habitual"])
    urgencia, detalle = _urgencia(veredicto, habitual["viajes"], unidad["viajes_semana"])
    return {"matriz": matriz, "veredicto": veredicto, "urgencia": urgencia,
            "detalle_urgencia": detalle, "servicio_vencido": desgaste_vencido}


def evaluar_unidad(unidad):
    """Punto de entrada principal. Recibe un diccionario con los datos de la
    unidad (los opcionales pueden ser None) y regresa la evaluación completa."""
    faltantes = datos_faltantes(unidad)
    peor = {campo: CAMPOS_OPCIONALES[campo][0] for campo in faltantes}
    resultado = _evaluar_completa(_completar(unidad, peor))

    analisis = []
    for campo in faltantes:
        mejor = _evaluar_completa(_completar(unidad, {**peor, campo: CAMPOS_OPCIONALES[campo][1]}))
        cambia = (mejor["veredicto"] != resultado["veredicto"]
                  or mejor["urgencia"] != resultado["urgencia"])
        analisis.append({
            "campo": campo,
            "etiqueta": ETIQUETAS[campo],
            "decisivo": cambia,
            "supuesto": peor[campo],
            "por_que": CAMPOS_OPCIONALES[campo][2],
            "veredicto_mejor_caso": f"{mejor['veredicto']} / urgencia {mejor['urgencia'].lower()}",
        })

    resultado["datos_faltantes"] = analisis
    return resultado