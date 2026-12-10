"""Pruebas de la lectura y evaluación de flota."""

from io import BytesIO
from pathlib import Path

import pandas as pd

from motor.flota import evaluar_flota, leer_flota, plantilla

RUTA_EJEMPLO = Path(__file__).resolve().parent.parent / "data" / "flota_ficticia.csv"


def test_la_plantilla_se_lee_sin_errores_ni_avisos():
    contenido = plantilla().to_csv(index=False).encode("utf-8-sig")
    tabla = pd.read_csv(BytesIO(contenido), dtype=str, keep_default_na=False, encoding="utf-8-sig")
    unidades, avisos, errores = leer_flota(tabla)
    assert len(unidades) == 2
    assert avisos == [] and errores == []


def test_fila_sin_km_se_omite_con_error():
    tabla = pd.DataFrame([{"id": "X-1", "km_desde_servicio": "abc"}])
    unidades, _, errores = leer_flota(tabla)
    assert unidades == []
    assert "X-1" in errores[0]


def test_datos_desconocidos_generan_avisos_y_no_detienen_la_evaluacion():
    tabla = pd.DataFrame([{"id": "Y-1", "km_desde_servicio": "5000", "tipo_unidad": "Camioneta",
                           "sintomas": "Ruido al frenar;Chillido", "carga_pct": "150"}])
    unidades, avisos, errores = leer_flota(tabla)
    assert len(unidades) == 1 and errores == []
    assert unidades[0]["tipo_unidad"] is None
    assert unidades[0]["sintomas"] == ["Ruido al frenar"]
    assert len(avisos) == 3


def test_flota_de_ejemplo_tiene_los_tres_veredictos_y_la_cola_ordenada():
    tabla = pd.read_csv(RUTA_EJEMPLO, dtype=str, keep_default_na=False)
    unidades, avisos, errores = leer_flota(tabla)
    assert avisos == [] and errores == []
    cola, plan, resumen = evaluar_flota(unidades)
    assert all(resumen[v] > 0 for v in ("Intervenir", "Revisar", "Mantener"))
    assert len(plan) == len(unidades)
    assert cola.iloc[0]["Urgencia"] == "Inmediata"
    assert "Mantener" not in set(cola["Veredicto"])