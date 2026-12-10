import streamlit as st

from vistas import unidad

st.set_page_config(page_title="Viajes Restantes", page_icon="🚌", layout="wide")

st.title("Viajes Restantes")
st.write("Triage de mantenimiento de flota: cuántos viajes le quedan a cada unidad "
         "en cada tipo de ruta, con qué urgencia intervenir y qué datos faltan para decidir.")

unidad.mostrar()