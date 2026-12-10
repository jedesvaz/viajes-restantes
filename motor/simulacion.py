"""Cálculo de variables de entrada y simulación de viajes restantes por ruta."""

from motor.difuso import evaluar_riesgo
from motor.parametros import (
    MAX_VIAJES,
    SEVERIDAD_CODIGO,
    SINTOMAS,
    SISTEMAS,
    TIPOS_RUTA,
    TIPOS_UNIDAD,
    UMBRAL_INTERVENIR,
)
from motor.reglas_duras import evaluar_reglas_duras


def calcular_severidad(unidad):
    """Severidad 0 a 10 a partir de síntomas y código de falla.

    Se toma el valor más alto entre los síntomas (peso x criticidad del sistema)
    y el código. Si un síntoma y el código apuntan al mismo sistema, se suma 1:
    dos señales independientes del mismo problema aumentan la certeza.
    """
    sistemas_con_sintoma = set()
    severidad = 0.0
    for sintoma in unidad.get("sintomas", []):
        datos = SINTOMAS[sintoma]
        sistemas_con_sintoma.add(datos["sistema"])
        severidad = max(severidad, datos["peso"] * SISTEMAS[datos["sistema"]]["critico"])

    sistema_codigo = unidad.get("codigo_sistema")
    if sistema_codigo:
        severidad = max(severidad, SEVERIDAD_CODIGO[unidad["codigo_severidad"]])
        if sistema_codigo in sistemas_con_sintoma:
            severidad += 1.0

    return min(severidad, 10.0)


def calcular_exigencia(ruta, carga_pct):
    """Exigencia 0 a 10: terreno de la ruta ajustado por la carga (±1.5)."""
    base = TIPOS_RUTA[ruta]["exigencia_base"]
    ajuste_carga = (carga_pct - 50.0) / 50.0 * 1.5
    return min(max(base + ajuste_carga, 0.0), 10.0)


def simular_ruta(unidad, ruta):
    """Cuenta cuántos viajes puede hacer la unidad en una ruta antes de cruzar
    el umbral de intervención.

    Supuesto: los síntomas se mantienen constantes durante la simulación. En
    la realidad suelen empeorar, así que el resultado es un máximo optimista.
    """
    motivo_bloqueo = evaluar_reglas_duras(unidad, ruta)
    if motivo_bloqueo:
        return {"ruta": ruta, "viajes": 0, "bloqueada": True, "riesgo_actual": None,
                "motivo": motivo_bloqueo, "curva": []}

    intervalo = TIPOS_UNIDAD[unidad["tipo_unidad"]]["intervalo_km"]
    datos_ruta = TIPOS_RUTA[ruta]
    desgaste_por_viaje = datos_ruta["km_por_viaje"] * datos_ruta["factor_desgaste"] / intervalo

    severidad = calcular_severidad(unidad)
    exigencia = calcular_exigencia(ruta, unidad["carga_pct"])
    desgaste = unidad["km_desde_servicio"] / intervalo

    actual = evaluar_riesgo(desgaste, severidad, exigencia)
    curva = [actual["riesgo"]]
    viajes = 0
    while curva[-1] < UMBRAL_INTERVENIR and viajes < MAX_VIAJES:
        viajes += 1
        curva.append(evaluar_riesgo(desgaste + viajes * desgaste_por_viaje,
                                    severidad, exigencia)["riesgo"])

    # Si el último viaje simulado cruzó el umbral, ese viaje ya no se cuenta.
    if curva[-1] >= UMBRAL_INTERVENIR and viajes > 0:
        viajes -= 1

    return {"ruta": ruta, "viajes": viajes, "bloqueada": False,
            "riesgo_actual": actual["riesgo"], "motivo": actual["regla_dominante"],
            "curva": curva}