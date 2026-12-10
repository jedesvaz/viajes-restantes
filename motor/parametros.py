"""Parámetros operativos de la solución.

Todos los valores son FICTICIOS y están pensados para ajustarse por cada base
de operación. Viven en un solo archivo para que calibrarlos no requiera tocar
la lógica del motor.
"""

# Intervalo de servicio preventivo por tipo de unidad (km).
TIPOS_UNIDAD = {
    "Van de personal (15)": {"intervalo_km": 15_000},
    "Autobús de personal (40)": {"intervalo_km": 25_000},
    "Autobús escolar": {"intervalo_km": 25_000},
    "Tractocamión de carga": {"intervalo_km": 40_000},
}

# Tipos de ruta: km por viaje, factor de desgaste (cuánto "envejece" la unidad
# cada km en ese terreno) y exigencia base del terreno (0 a 10).
TIPOS_RUTA = {
    "Urbana": {"km_por_viaje": 60, "factor_desgaste": 1.0, "exigencia_base": 3.0},
    "Carretera plana": {"km_por_viaje": 300, "factor_desgaste": 0.8, "exigencia_base": 4.0},
    "Sierra": {"km_por_viaje": 250, "factor_desgaste": 1.8, "exigencia_base": 8.0},
}

# Sistemas de la unidad. "critico" multiplica la severidad de sus síntomas;
# "seguridad" indica si una falla puede poner en riesgo vidas.
SISTEMAS = {
    "Frenos": {"critico": 1.2, "seguridad": True},
    "Dirección": {"critico": 1.2, "seguridad": True},
    "Llantas": {"critico": 1.1, "seguridad": True},
    "Motor": {"critico": 1.0, "seguridad": False},
    "Transmisión": {"critico": 1.0, "seguridad": False},
    "Suspensión": {"critico": 0.9, "seguridad": False},
    "Eléctrico": {"critico": 0.8, "seguridad": False},
}

# Síntomas que puede reportar el operador: sistema afectado y peso base (0 a 10).
SINTOMAS = {
    "Vibración al frenar": {"sistema": "Frenos", "peso": 7},
    "Ruido al frenar": {"sistema": "Frenos", "peso": 5},
    "Frenado con jalón hacia un lado": {"sistema": "Frenos", "peso": 6},
    "Pérdida de presión de aire": {"sistema": "Frenos", "peso": 9},
    "Juego excesivo en el volante": {"sistema": "Dirección", "peso": 7},
    "Desgaste irregular de llantas": {"sistema": "Llantas", "peso": 5},
    "Sobrecalentamiento": {"sistema": "Motor", "peso": 8},
    "Humo en el escape": {"sistema": "Motor", "peso": 6},
    "Pérdida de potencia": {"sistema": "Motor", "peso": 5},
    "Cambios bruscos": {"sistema": "Transmisión", "peso": 5},
    "Golpeteo en suspensión": {"sistema": "Suspensión", "peso": 4},
    "Testigo eléctrico encendido": {"sistema": "Eléctrico", "peso": 3},
}

# Severidad de un código de falla activo (estilo SAE J1939) en escala 0 a 10.
SEVERIDAD_CODIGO = {"Informativa": 2.0, "Advertencia": 5.0, "Crítica": 9.0}

# Umbral de riesgo a partir del cual la unidad ya no debe salir a esa ruta.
UMBRAL_INTERVENIR = 65.0

# Tope de la simulación: más allá de esto se reporta "50+".
MAX_VIAJES = 50

# Con menos viajes que esto en alguna ruta, el veredicto pasa a "Revisar".
VIAJES_MINIMOS_MANTENER = 5