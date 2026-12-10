"""Vista "Flota": evalúa todas las unidades y arma la cola del taller y el plan
de asignación del día, con carga de CSV propio y exportación a Excel."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from motor.flota import evaluar_flota, leer_flota, plantilla
from motor.parametros import MAX_VIAJES, TIPOS_RUTA, VIAJES_MINIMOS_MANTENER

RUTA_EJEMPLO = Path(__file__).resolve().parent.parent / "data" / "flota_ficticia.csv"

FLOTA_EJEMPLO = "Flota de ejemplo (30 unidades ficticias)"
FLOTA_PROPIA = "Subir mi archivo (CSV o Excel)"


def _leer_archivo(archivo):
    if archivo.name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(archivo, dtype=str).fillna("")
    return pd.read_csv(archivo, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def _color_viajes(valor):
    """Fondo de cada celda del plan según los viajes restantes."""
    if valor == "0":
        return "background-color: #FCEBEB; color: #791F1F"
    if valor == f"{MAX_VIAJES}+" or (valor.isdigit() and int(valor) >= VIAJES_MINIMOS_MANTENER):
        return "background-color: #EAF3DE; color: #27500A"
    return "background-color: #FAEEDA; color: #633806"


def _excel(cola, plan):
    salida = BytesIO()
    with pd.ExcelWriter(salida, engine="openpyxl") as libro:
        for nombre, tabla in (("Cola del taller", cola), ("Plan de asignación", plan)):
            tabla.to_excel(libro, sheet_name=nombre, index=False)
            hoja = libro.sheets[nombre]
            for columna in hoja.columns:
                ancho = max(len(str(celda.value or "")) for celda in columna)
                hoja.column_dimensions[columna[0].column_letter].width = min(ancho + 2, 60)
            hoja.freeze_panes = "A2"
    return salida.getvalue()


def _origen_de_datos():
    origen = st.radio("Datos de la flota", [FLOTA_EJEMPLO, FLOTA_PROPIA], horizontal=True)
    if origen == FLOTA_EJEMPLO:
        return pd.read_csv(RUTA_EJEMPLO, dtype=str, keep_default_na=False)

    st.download_button(
        "Descargar plantilla CSV",
        plantilla().to_csv(index=False).encode("utf-8-sig"),
        file_name="plantilla_flota.csv",
        mime="text/csv",
        help="Columnas esperadas con dos filas de ejemplo. Los síntomas van separados por «;». "
             "Deja vacío lo que no sepas.",
    )
    archivo = st.file_uploader("Archivo de la flota", type=["csv", "xlsx"])
    if archivo is None:
        st.info("Sube un archivo con el formato de la plantilla para evaluar tu flota.")
        return None
    return _leer_archivo(archivo)


def mostrar():
    st.caption("Evalúa todas las unidades a la vez: qué entra primero al taller y "
               "a qué rutas puede salir cada unidad hoy.")
    tabla = _origen_de_datos()
    if tabla is None:
        return

    unidades, avisos, errores = leer_flota(tabla)
    for error in errores:
        st.error(error)
    if avisos:
        with st.expander(f"{len(avisos)} avisos de validación"):
            for aviso in avisos:
                st.write(f"- {aviso}")
    if not unidades:
        return

    cola, plan, resumen = evaluar_flota(unidades)

    total, intervenir, revisar, mantener = st.columns(4)
    total.metric("Unidades evaluadas", len(unidades))
    intervenir.metric("Intervenir", resumen["Intervenir"])
    revisar.metric("Revisar", resumen["Revisar"])
    mantener.metric("Mantener", resumen["Mantener"])

    st.subheader("Cola del taller")
    st.caption("Ordenada por urgencia y, dentro de cada urgencia, por los viajes que le quedan "
               "en su ruta habitual. Las unidades en «Mantener» no aparecen.")
    if cola.empty:
        st.success("Ninguna unidad requiere taller por ahora.")
    else:
        st.dataframe(cola, hide_index=True, width="stretch")

    st.subheader("Plan de asignación del día")
    st.caption("Viajes restantes por tipo de ruta. Verde: apta; ámbar: pocos viajes; "
               "rojo: no debe salir a esa ruta.")
    estilo = plan.style.map(_color_viajes, subset=list(TIPOS_RUTA))
    st.dataframe(estilo, hide_index=True, width="stretch")

    st.download_button(
        "Descargar cola y plan en Excel",
        _excel(cola, plan),
        file_name="plan_mantenimiento_flota.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )