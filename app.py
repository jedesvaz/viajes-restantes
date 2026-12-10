import streamlit as st

st.set_page_config(page_title="Viajes Restantes", page_icon="🚌", layout="wide")

st.title("Viajes Restantes")
st.write("Triage de mantenimiento de flota: cuántos viajes le quedan a cada unidad en cada tipo de ruta.")

viajes = st.slider("Prueba de despliegue: viajes por semana", 1, 20, 10)
st.write(f"Si este texto cambia al mover el slider, el despliegue funciona ({viajes} viajes).")