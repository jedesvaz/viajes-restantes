"""Pruebas del motor. El caso del PDF del reto es la prueba principal."""

import numpy as np

from motor.difuso import evaluar_riesgo
from motor.evaluacion import evaluar_unidad
from motor.pertenencia import trapecio, triangulo
from motor.reglas_duras import evaluar_reglas_duras


def unidad_base(**cambios):
    unidad = {
        "km_desde_servicio": 8_000,
        "tipo_unidad": "Autobús de personal (40)",
        "codigo_sistema": None,
        "codigo_severidad": None,
        "sintomas": [],
        "carga_pct": 60.0,
        "ruta_habitual": "Urbana",
        "viajes_semana": 10.0,
    }
    unidad.update(cambios)
    return unidad


# --- Funciones de pertenencia ---------------------------------------------

def test_triangulo_pico_y_extremos():
    assert triangulo(5, 0, 5, 10) == 1.0
    assert triangulo(0, 0, 5, 10) == 0.0
    assert triangulo(2.5, 0, 5, 10) == 0.5


def test_trapecio_con_hombro_izquierdo():
    valores = trapecio(np.array([0.0, 1.0, 3.0]), 0, 0, 1, 2)
    assert list(valores) == [1.0, 1.0, 0.0]


# --- Motor difuso ---------------------------------------------------------

def test_unidad_sana_tiene_riesgo_bajo():
    assert evaluar_riesgo(desgaste=0.3, severidad=0, exigencia=3)["riesgo"] < 35


def test_riesgo_sube_con_la_severidad():
    leve = evaluar_riesgo(1.0, 1, 5)["riesgo"]
    severa = evaluar_riesgo(1.0, 9, 5)["riesgo"]
    assert severa > leve


# --- Reglas duras -----------------------------------------------------------

def test_codigo_critico_en_frenos_bloquea_todas_las_rutas():
    unidad = unidad_base(codigo_sistema="Frenos", codigo_severidad="Crítica")
    for ruta in ("Urbana", "Carretera plana", "Sierra"):
        assert evaluar_reglas_duras(unidad, ruta) is not None


def test_sintoma_de_frenos_bloquea_solo_la_sierra():
    unidad = unidad_base(sintomas=["Vibración al frenar"])
    assert evaluar_reglas_duras(unidad, "Sierra") is not None
    assert evaluar_reglas_duras(unidad, "Urbana") is None


# --- Caso del PDF del reto -------------------------------------------------

def caso_pdf():
    """82,000 km desde el servicio, código de falla en frenos, vibración al
    frenar en carretera de sierra. Lo que el caso no dice queda en None."""
    return unidad_base(
        km_desde_servicio=82_000,
        tipo_unidad=None,
        codigo_sistema="Frenos",
        codigo_severidad=None,
        sintomas=["Vibración al frenar"],
        carga_pct=None,
        ruta_habitual="Sierra",
        viajes_semana=None,
    )


def test_caso_pdf_intervenir_de_inmediato():
    resultado = evaluar_unidad(caso_pdf())
    assert resultado["veredicto"] == "Intervenir"
    assert resultado["urgencia"] == "Inmediata"
    assert all(fila["viajes"] == 0 for fila in resultado["matriz"])


def test_caso_pdf_ningun_dato_faltante_cambia_la_decision():
    resultado = evaluar_unidad(caso_pdf())
    campos = {d["campo"] for d in resultado["datos_faltantes"]}
    assert {"tipo_unidad", "codigo_severidad", "carga_pct", "viajes_semana"} <= campos
    assert not any(d["decisivo"] for d in resultado["datos_faltantes"])


def test_caso_pdf_sigue_en_intervenir_aun_con_codigo_informativo():
    unidad = caso_pdf()
    unidad["codigo_severidad"] = "Informativa"
    assert evaluar_unidad(unidad)["veredicto"] == "Intervenir"


# --- Datos faltantes decisivos ---------------------------------------------

def test_severidad_del_codigo_es_decisiva_en_un_caso_ambiguo():
    unidad = unidad_base(
        km_desde_servicio=12_000,
        codigo_sistema="Frenos",
        codigo_severidad=None,
        sintomas=["Ruido al frenar"],
    )
    resultado = evaluar_unidad(unidad)
    decisivos = [d["campo"] for d in resultado["datos_faltantes"] if d["decisivo"]]
    assert decisivos == ["codigo_severidad"]


def test_unidad_sana_se_mantiene():
    resultado = evaluar_unidad(unidad_base())
    assert resultado["veredicto"] == "Mantener"
    assert resultado["datos_faltantes"] == []