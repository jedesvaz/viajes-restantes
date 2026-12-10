"""Evaluación de una flota completa a partir de una tabla (CSV o Excel).

Convierte cada fila en una unidad, valida los datos con mensajes claros,
evalúa todas las unidades y arma dos vistas de trabajo:
  - la cola del taller (qué unidad entra primero y qué revisar), y
  - el plan de asignación (a qué rutas puede salir cada unidad hoy).
"""

import pandas as pd

from motor.evaluacion import evaluar_unidad
from motor.parametros import (
    MAX_VIAJES,
    SEVERIDAD_CODIGO,
    SINTOMAS,
    SISTEMAS,
    TIPOS_RUTA,
    TIPOS_UNIDAD,
    VIAJES_MINIMOS_MANTENER,
)

COLUMNAS = [
    "id", "tipo_unidad", "km_desde_servicio", "codigo_sistema", "codigo_severidad",
    "codigo", "sintomas", "carga_pct", "ruta_habitual", "viajes_semana",
]

SEPARADOR_SINTOMAS = ";"

ORDEN_URGENCIA = {"Inmediata": 0, "Alta": 1, "Media": 2, "Baja": 3}


def plantilla():
    """Tabla vacía con las columnas esperadas y dos filas de ejemplo."""
    return pd.DataFrame([
        {"id": "AUT-0001", "tipo_unidad": "Autobús de personal (40)", "km_desde_servicio": 18000,
         "codigo_sistema": "Frenos", "codigo_severidad": "Advertencia", "codigo": "SPN 521 FMI 2",
         "sintomas": "Ruido al frenar;Frenado con jalón hacia un lado", "carga_pct": 70,
         "ruta_habitual": "Urbana", "viajes_semana": 10},
        {"id": "VAN-0002", "tipo_unidad": "", "km_desde_servicio": 9000,
         "codigo_sistema": "", "codigo_severidad": "", "codigo": "",
         "sintomas": "", "carga_pct": "", "ruta_habitual": "Sierra", "viajes_semana": ""},
    ], columns=COLUMNAS)


def _vacio(valor):
    return valor is None or (isinstance(valor, float) and pd.isna(valor)) or str(valor).strip() == ""


def _texto(valor):
    return None if _vacio(valor) else str(valor).strip()


def _numero(valor):
    if _vacio(valor):
        return None
    try:
        return float(str(valor).replace(",", "").strip())
    except ValueError:
        return "invalido"


def _de_catalogo(valor, catalogo, nombre_campo, fila, avisos):
    texto = _texto(valor)
    if texto is None:
        return None
    if texto not in catalogo:
        avisos.append(f"Fila {fila}: {nombre_campo} «{texto}» no se reconoce; se trató como desconocido.")
        return None
    return texto


def leer_flota(tabla):
    """Convierte la tabla en una lista de unidades.

    Regresa (unidades, avisos, errores). Una fila con error (sin km válidos)
    se omite; un aviso indica un dato que se trató como desconocido.
    """
    faltan = [c for c in ("id", "km_desde_servicio") if c not in tabla.columns]
    if faltan:
        return [], [], [f"Faltan columnas obligatorias: {', '.join(faltan)}. Descarga la plantilla."]

    unidades, avisos, errores = [], [], []
    for posicion, registro in enumerate(tabla.to_dict("records"), start=2):
        identificador = _texto(registro.get("id")) or f"Fila {posicion}"
        km = _numero(registro.get("km_desde_servicio"))
        if km is None or km == "invalido" or km < 0:
            errores.append(f"Fila {posicion} ({identificador}): km desde el servicio vacío o inválido; se omitió.")
            continue

        sintomas = []
        for sintoma in (_texto(registro.get("sintomas")) or "").split(SEPARADOR_SINTOMAS):
            sintoma = sintoma.strip()
            if not sintoma:
                continue
            if sintoma in SINTOMAS:
                sintomas.append(sintoma)
            else:
                avisos.append(f"Fila {posicion}: síntoma «{sintoma}» no se reconoce; se ignoró.")

        carga = _numero(registro.get("carga_pct"))
        if carga == "invalido" or (carga is not None and not 0 <= carga <= 100):
            avisos.append(f"Fila {posicion}: carga fuera de 0 a 100; se trató como desconocida.")
            carga = None

        viajes = _numero(registro.get("viajes_semana"))
        if viajes == "invalido" or (viajes is not None and viajes <= 0):
            avisos.append(f"Fila {posicion}: viajes por semana inválidos; se trataron como desconocidos.")
            viajes = None

        codigo_sistema = _de_catalogo(registro.get("codigo_sistema"), SISTEMAS,
                                      "sistema del código", posicion, avisos)
        unidades.append({
            "id": identificador,
            "km_desde_servicio": km,
            "tipo_unidad": _de_catalogo(registro.get("tipo_unidad"), TIPOS_UNIDAD,
                                        "tipo de unidad", posicion, avisos),
            "codigo_sistema": codigo_sistema,
            "codigo_severidad": (_de_catalogo(registro.get("codigo_severidad"), SEVERIDAD_CODIGO,
                                              "severidad del código", posicion, avisos)
                                 if codigo_sistema else None),
            "codigo": _texto(registro.get("codigo")),
            "sintomas": sintomas,
            "carga_pct": carga,
            "ruta_habitual": _de_catalogo(registro.get("ruta_habitual"), TIPOS_RUTA,
                                          "ruta habitual", posicion, avisos),
            "viajes_semana": viajes,
        })
    return unidades, avisos, errores


def _sistemas_a_revisar(unidad):
    """Sistemas señalados por síntomas o código; los de seguridad primero."""
    sistemas = {SINTOMAS[s]["sistema"] for s in unidad["sintomas"]}
    if unidad["codigo_sistema"]:
        sistemas.add(unidad["codigo_sistema"])
    if not sistemas:
        return "Servicio preventivo general"
    ordenados = sorted(sistemas, key=lambda s: (not SISTEMAS[s]["seguridad"], s))
    return ", ".join(ordenados)


def _texto_viajes(fila):
    if fila["viajes"] >= MAX_VIAJES:
        return f"{MAX_VIAJES}+"
    return str(fila["viajes"])


def _recomendacion(unidad, resultado):
    viajes = {fila["ruta"]: fila["viajes"] for fila in resultado["matriz"]}
    if all(v == 0 for v in viajes.values()):
        return "No sale: enviar a taller"
    habitual = unidad["ruta_habitual"]
    if habitual and viajes[habitual] >= VIAJES_MINIMOS_MANTENER:
        return f"Puede seguir en su ruta habitual ({habitual})"
    alternativas = [r for r, v in viajes.items() if r != habitual and v >= VIAJES_MINIMOS_MANTENER]
    if alternativas:
        mejor = max(alternativas, key=lambda r: TIPOS_RUTA[r]["exigencia_base"])
        return f"Reasignar a {mejor} mientras se programa el taller"
    return "Solo viajes cortos y programar taller"


def evaluar_flota(unidades):
    """Evalúa todas las unidades y regresa (cola_taller, plan_asignacion, resumen)."""
    filas_cola, filas_plan = [], []
    resumen = {"Intervenir": 0, "Revisar": 0, "Mantener": 0}

    for unidad in unidades:
        resultado = evaluar_unidad(unidad)
        resumen[resultado["veredicto"]] += 1
        habitual = next((f for f in resultado["matriz"]
                         if f["ruta"] == (unidad["ruta_habitual"] or "Sierra")), None)
        decisivos = [d["etiqueta"] for d in resultado["datos_faltantes"] if d["decisivo"]]

        filas_plan.append({
            "Unidad": unidad["id"],
            "Tipo": unidad["tipo_unidad"] or "Desconocido",
            "Ruta habitual": unidad["ruta_habitual"] or "Desconocida",
            **{fila["ruta"]: _texto_viajes(fila) for fila in resultado["matriz"]},
            "Recomendación": _recomendacion(unidad, resultado),
        })

        if resultado["veredicto"] == "Mantener":
            continue
        filas_cola.append({
            "Unidad": unidad["id"],
            "Tipo": unidad["tipo_unidad"] or "Desconocido",
            "Veredicto": resultado["veredicto"],
            "Urgencia": resultado["urgencia"],
            "Detalle": (("Servicio preventivo vencido. " if resultado["servicio_vencido"] else "")
                        + resultado["detalle_urgencia"]),
            "Revisar primero": _sistemas_a_revisar(unidad),
            "Código": unidad["codigo"] or "",
            "Datos decisivos que faltan": ", ".join(decisivos) or "Ninguno",
            "_orden": (ORDEN_URGENCIA[resultado["urgencia"]], habitual["viajes"] if habitual else 0),
        })

    cola = pd.DataFrame(filas_cola)
    if not cola.empty:
        cola = cola.sort_values("_orden").drop(columns="_orden").reset_index(drop=True)
        cola.insert(0, "Prioridad", range(1, len(cola) + 1))
    plan = pd.DataFrame(filas_plan)
    return cola, plan, resumen