"""Vista "Evaluar unidad": formulario, matriz de viajes, gráfica y datos faltantes."""

import altair as alt
import pandas as pd
import streamlit as st

from motor.evaluacion import evaluar_unidad
from motor.parametros import (
    MAX_VIAJES,
    SEVERIDAD_CODIGO,
    SINTOMAS,
    SISTEMAS,
    TIPOS_RUTA,
    TIPOS_UNIDAD,
    UMBRAL_INTERVENIR,
)

NO_SE = "No sé"
SIN_CODIGO = "Sin código activo"

# Ejemplos precargados para la demo: el caso del PDF, una unidad en zona gris,
# un caso donde un dato faltante es decisivo y una unidad sana.
EJEMPLOS = {
    "Caso del reto (PDF)": {
        "u_id": "Unidad del caso", "u_tipo": NO_SE, "u_km": 82_000,
        "u_cod_sistema": "Frenos", "u_cod_severidad": NO_SE, "u_cod_texto": "",
        "u_sintomas": ["Vibración al frenar"], "u_carga": None,
        "u_ruta": "Sierra", "u_viajes_semana": None,
    },
    "Zona gris: aún puede trabajar": {
        "u_id": "AUT-0233", "u_tipo": "Autobús de personal (40)", "u_km": 30_000,
        "u_cod_sistema": SIN_CODIGO, "u_cod_severidad": NO_SE, "u_cod_texto": "",
        "u_sintomas": ["Pérdida de potencia"], "u_carga": 80.0,
        "u_ruta": "Sierra", "u_viajes_semana": 6.0,
    },
    "Caso ambiguo: código sin severidad": {
        "u_id": "AUT-0412", "u_tipo": "Autobús de personal (40)", "u_km": 12_000,
        "u_cod_sistema": "Frenos", "u_cod_severidad": NO_SE, "u_cod_texto": "SPN 521 FMI 2",
        "u_sintomas": ["Ruido al frenar"], "u_carga": 60.0,
        "u_ruta": "Urbana", "u_viajes_semana": 10.0,
    },
    "Unidad sana": {
        "u_id": "VAN-0107", "u_tipo": "Van de personal (15)", "u_km": 4_000,
        "u_cod_sistema": SIN_CODIGO, "u_cod_severidad": NO_SE, "u_cod_texto": "",
        "u_sintomas": [], "u_carga": 70.0, "u_ruta": "Urbana", "u_viajes_semana": 12.0,
    },
}

ESTILO_VEREDICTO = {"Intervenir": st.error, "Revisar": st.warning, "Mantener": st.success}


def _cargar_ejemplo(nombre):
    for clave, valor in EJEMPLOS[nombre].items():
        st.session_state[clave] = valor


def _texto_viajes(fila):
    if fila["bloqueada"] or fila["viajes"] == 0:
        return "0"
    if fila["viajes"] >= MAX_VIAJES:
        return f"{MAX_VIAJES}+"
    return str(fila["viajes"])


def _estado(fila):
    if fila["bloqueada"]:
        return "Bloqueada por regla de seguridad"
    if fila["viajes"] == 0:
        return "No debe salir"
    if fila["viajes"] < 5:
        return "Pocos viajes: programar taller"
    return "Apta"


def _formulario():
    st.caption("Carga un ejemplo o captura los datos de una unidad. "
               "Lo que no sepas déjalo en «No sé»: se evalúa con el peor caso.")
    columnas = st.columns(len(EJEMPLOS))
    for columna, nombre in zip(columnas, EJEMPLOS):
        columna.button(nombre, on_click=_cargar_ejemplo, args=(nombre,), width="stretch")

    izquierda, derecha = st.columns(2)
    with izquierda:
        st.text_input("Identificador de la unidad", key="u_id", placeholder="Ej. AUT-0412")
        st.selectbox("Tipo de unidad", [NO_SE, *TIPOS_UNIDAD], key="u_tipo")
        st.number_input("Km desde el último servicio", min_value=0, step=1_000, key="u_km")
        st.multiselect("Síntomas reportados por el operador", list(SINTOMAS), key="u_sintomas")
        st.selectbox("Ruta habitual", [NO_SE, *TIPOS_RUTA], key="u_ruta")
    with derecha:
        st.selectbox("Código de falla activo: sistema", [SIN_CODIGO, *SISTEMAS], key="u_cod_sistema")
        st.selectbox("Código de falla activo: severidad", [NO_SE, *SEVERIDAD_CODIGO],
                     key="u_cod_severidad",
                     disabled=st.session_state.get("u_cod_sistema", SIN_CODIGO) == SIN_CODIGO)
        st.text_input("Código (opcional, formato J1939)", key="u_cod_texto",
                      placeholder="Ej. SPN 521 FMI 2")
        st.number_input("Carga habitual (%)", min_value=0.0, max_value=100.0, step=10.0,
                        value=None, key="u_carga", placeholder="Vacío si no lo sabes")
        st.number_input("Viajes por semana", min_value=1.0, max_value=50.0, step=1.0,
                        value=None, key="u_viajes_semana", placeholder="Vacío si no lo sabes")


def _unidad_desde_formulario():
    estado = st.session_state
    hay_codigo = estado.get("u_cod_sistema", SIN_CODIGO) != SIN_CODIGO
    return {
        "id": estado.get("u_id") or "Unidad sin identificador",
        "km_desde_servicio": float(estado.get("u_km") or 0),
        "tipo_unidad": None if estado.get("u_tipo", NO_SE) == NO_SE else estado["u_tipo"],
        "codigo_sistema": estado["u_cod_sistema"] if hay_codigo else None,
        "codigo_severidad": (estado["u_cod_severidad"]
                             if hay_codigo and estado.get("u_cod_severidad", NO_SE) != NO_SE
                             else None),
        "codigo": estado.get("u_cod_texto") or None,
        "sintomas": estado.get("u_sintomas", []),
        "carga_pct": estado.get("u_carga"),
        "ruta_habitual": None if estado.get("u_ruta", NO_SE) == NO_SE else estado["u_ruta"],
        "viajes_semana": estado.get("u_viajes_semana"),
    }


def _grafica(matriz):
    filas = []
    for fila in matriz:
        for viaje, riesgo in enumerate(fila["curva"]):
            filas.append({"Viaje": viaje, "Riesgo": riesgo, "Ruta": fila["ruta"]})
    if not filas:
        return None
    datos = pd.DataFrame(filas)
    lineas = alt.Chart(datos).mark_line(point=True).encode(
        x=alt.X("Viaje:Q", title="Viajes desde hoy"),
        y=alt.Y("Riesgo:Q", title="Riesgo mecánico", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("Ruta:N", title="Ruta"),
        tooltip=["Ruta", "Viaje", "Riesgo"],
    )
    umbral = alt.Chart(pd.DataFrame({"y": [UMBRAL_INTERVENIR]})).mark_rule(
        strokeDash=[6, 4], color="#A32D2D").encode(y="y:Q")
    return (lineas + umbral).properties(height=320)


def _resultado(unidad, resultado):
    st.divider()
    mostrar = ESTILO_VEREDICTO[resultado["veredicto"]]
    mostrar(f"**{unidad['id']}: {resultado['veredicto'].upper()}**  ·  "
            f"Urgencia {resultado['urgencia'].lower()}: {resultado['detalle_urgencia']}")

    st.subheader("Viajes restantes por tipo de ruta")
    tabla = pd.DataFrame([{
        "Ruta": fila["ruta"],
        "Viajes restantes": _texto_viajes(fila),
        "Estado": _estado(fila),
        "Riesgo actual": "-" if fila["riesgo_actual"] is None else fila["riesgo_actual"],
        "Motivo": fila["motivo"],
    } for fila in resultado["matriz"]])
    st.dataframe(tabla, hide_index=True, width="stretch")

    grafica = _grafica(resultado["matriz"])
    if grafica is not None:
        st.caption(f"Evolución del riesgo viaje a viaje. La línea punteada es el umbral "
                   f"de intervención ({UMBRAL_INTERVENIR:.0f}). Las rutas bloqueadas no se grafican.")
        st.altair_chart(grafica, width="stretch")

    st.subheader("Datos faltantes")
    if not resultado["datos_faltantes"]:
        st.write("Ninguno: la evaluación usa datos completos.")
    for dato in resultado["datos_faltantes"]:
        if dato["decisivo"]:
            st.warning(f"**{dato['etiqueta']}: decisivo.** Se asumió «{dato['supuesto']}». "
                       f"Con el mejor valor posible el resultado sería: {dato['veredicto_mejor_caso']}. "
                       f"{dato['por_que']}.")
        else:
            st.info(f"**{dato['etiqueta']}: no cambia la decisión.** Se asumió «{dato['supuesto']}». "
                    f"{dato['por_que']}; conviene registrarlo para el diagnóstico.")


def mostrar():
    _formulario()
    if st.button("Evaluar unidad", type="primary"):
        unidad = _unidad_desde_formulario()
        st.session_state["u_resultado"] = (unidad, evaluar_unidad(unidad))
    if "u_resultado" in st.session_state:
        _resultado(*st.session_state["u_resultado"])