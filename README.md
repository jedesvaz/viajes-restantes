# Viajes Restantes

Triage de mantenimiento de flota con lógica difusa. Para cada unidad responde cuántos viajes le quedan en cada tipo de ruta, si hay que mantener, revisar o intervenir, con qué urgencia, y qué datos faltan para decidir. Para la flota completa arma la cola del taller y el plan de asignación del día, exportables a Excel.

Proyecto del Hackatón Bécalos Traxión Tech Challenge (DEV.F, diciembre 2026), **Eje 3: Mantenimiento de flota**. Todos los datos y parámetros son ficticios.

**App desplegada:** [Clic Aquí](https://viajes-restantes-edfxwpowkmnv5fm2lkoywd.streamlit.app/)

## Problema

En una flota grande el mantenimiento suele ser reactivo: la unidad entra a taller cuando ya falló o cuando un operador reporta algo grave. Cuando hay un reporte, la decisión suele ser binaria (sale o no sale) y depende de la experiencia de quien la toma. Eso tiene dos costos: unidades que salen a rutas exigentes con fallas que no deberían, y unidades que se sacan de operación por completo cuando todavía podrían trabajar en rutas de menor exigencia.

## Para quién

- **Jefe de mantenimiento:** decide qué unidades entran a taller y con qué prioridad.
- **Despachador o coordinador de tráfico:** decide qué unidad sale a qué ruta cada día.

## Cómo funciona

1. Se capturan los datos de la unidad: tipo de unidad, km desde el último servicio, síntomas reportados por el operador, código de falla activo (sistema y severidad), carga habitual, ruta habitual y viajes por semana. Lo que no se sepa se marca como "No sé".
2. **Reglas duras de seguridad** (se evalúan primero y nada las puede suavizar):
   - R1: código de falla crítico en un sistema de seguridad (frenos, dirección, llantas) bloquea todas las rutas.
   - R2: síntoma activo en un sistema de seguridad bloquea las rutas de sierra.
3. **Motor de lógica difusa (Mamdani)** para las zonas grises. Combina tres variables:
   - Desgaste: km desde el servicio entre el intervalo de servicio de ese tipo de unidad.
   - Severidad: la peor señal entre síntomas y código, ponderada por lo crítico del sistema.
   - Exigencia: terreno de la ruta ajustado por la carga.

   Con 16 reglas legibles (por ejemplo, "síntomas severos con el servicio vencido → riesgo crítico") calcula un riesgo de 0 a 100.
4. **Simulación de viajes:** para cada tipo de ruta (urbana, carretera plana, sierra) suma el desgaste de un viaje a la vez y recalcula el riesgo hasta cruzar el umbral de intervención (65). El resultado es la matriz de **viajes restantes por ruta**.
5. **Veredicto y urgencia:**
   - Intervenir: 0 viajes en todas las rutas.
   - Revisar: alguna ruta con menos de 5 viajes o el servicio ya vencido.
   - Mantener: en cualquier otro caso.
   - La urgencia sale de los viajes restantes en su ruta habitual divididos entre sus viajes por semana.
6. **Datos faltantes:** se evalúa con el peor caso de cada dato desconocido y luego se repite con su mejor valor. Si el veredicto o la urgencia cambian, el dato se marca como **decisivo**; si no, como "no cambia la decisión".
7. **Flota completa:** se carga la flota de ejemplo (30 unidades ficticias) o un CSV/Excel propio con el formato de la plantilla descargable. Cada fila se valida con mensajes claros (por ejemplo, "Fila 12: síntoma no reconocido; se ignoró") y la app arma:
   - **Cola del taller:** unidades en Intervenir o Revisar, ordenadas por urgencia y por viajes restantes en su ruta habitual, con los sistemas a revisar primero (los de seguridad antes) y los datos decisivos que faltan.
   - **Plan de asignación del día:** viajes restantes de cada unidad en cada ruta, en colores, con una recomendación: seguir en su ruta, reasignar a una ruta de menor exigencia mientras se programa el taller, o no salir.
   - Ambas tablas se descargan en un Excel de dos hojas para enviarlo al taller o imprimirlo.

```mermaid
flowchart TD
    A[Datos de la unidad] --> B[Validar y marcar faltantes]
    B --> C{¿Regla dura activa?}
    C -- Sí --> D[Ruta bloqueada: 0 viajes]
    C -- No --> E[Motor difuso: riesgo actual]
    E --> F[Simular viajes hasta riesgo ≥ 65]
    D --> G[Matriz de viajes restantes]
    F --> G
    G --> H[Veredicto y urgencia]
    H --> I[Análisis de datos faltantes]
```

### El caso de ejemplo del reto

> Unidad con 82,000 km desde su último servicio, código de falla en frenos y vibración al frenar en carretera de sierra.

| Pregunta | Respuesta de la app |
|---|---|
| ¿Mantener, revisar o intervenir? | **Intervenir.** 0 viajes en las tres rutas. |
| ¿Con qué urgencia? | **Inmediata.** No debe salir a su próximo viaje. |
| ¿Qué datos faltan para decidir? | Tipo de unidad, severidad del código, carga y viajes por semana. **Ninguno cambia la decisión**: aun con un código solo informativo, el síntoma de frenos y el servicio vencido bastan para intervenir. Se deben registrar para el diagnóstico en taller. |

Este caso está cubierto por pruebas automatizadas en `tests/test_motor.py`, que corren en GitHub Actions en cada push.

## Cómo probarla

**En línea:**
1. Abre la app desplegada.
2. Pestaña "Evaluar una unidad": presiona un ejemplo ("Caso del reto (PDF)", "Zona gris", "Caso ambiguo" o "Unidad sana") y luego "Evaluar unidad".
3. Pestaña "Flota completa": revisa la cola del taller y el plan de asignación de la flota de ejemplo y descárgalos en Excel. Para probar con datos propios, elige "Subir mi archivo", descarga la plantilla, llénala y súbela.

**En local** (Python 3.12):

```bash
git clone https://github.com/jedesvaz/viajes-restantes.git
cd viajes-restantes
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Para correr las pruebas:

```bash
python -m pytest
```

En Windows con Smart App Control activo, ejecutar `streamlit` o `pytest` directamente puede estar bloqueado; usar siempre `python -m ...` como arriba.

## Estructura

```
motor/
  pertenencia.py    funciones de pertenencia trapezoidal y triangular (NumPy)
  difuso.py         conjuntos difusos, base de reglas e inferencia Mamdani
  parametros.py     tipos de unidad, rutas, síntomas y umbrales (ficticios, ajustables)
  reglas_duras.py   reglas de seguridad que bloquean rutas
  simulacion.py     severidad, exigencia y simulación de viajes restantes
  evaluacion.py     veredicto, urgencia y análisis de datos faltantes
  flota.py          lectura y validación de CSV, cola del taller y plan de asignación
vistas/
  unidad.py         interfaz de evaluación de una unidad
  flota.py          interfaz de flota, carga de archivos y exportación a Excel
data/
  flota_ficticia.csv  30 unidades ficticias (vans, autobuses de personal y escolares, tractocamiones)
tests/
  test_motor.py     pruebas del motor, incluido el caso del reto
  test_flota.py     pruebas de lectura, validación y evaluación de flota
.github/workflows/
  tests.yml         corre las pruebas en cada push y pull request
```

## Arquitectura

La interfaz solo captura datos y muestra resultados; toda la lógica vive en `motor/`, que es Python puro y se prueba sin Streamlit.

```mermaid
flowchart LR
    U(["Usuario: jefe de mantenimiento o despachador"])

    subgraph UI["Interfaz (Streamlit)"]
        VU["vistas/unidad.py<br/>Evaluar una unidad"]
        VF["vistas/flota.py<br/>Flota completa"]
    end

    subgraph MOTOR["Motor (Python puro)"]
        FL["flota.py<br/>lectura y validación de archivos"]
        EV["evaluacion.py<br/>veredicto, urgencia, datos faltantes"]
        SI["simulacion.py<br/>severidad, exigencia, viajes"]
        RD["reglas_duras.py<br/>reglas de seguridad R1 y R2"]
        DF["difuso.py<br/>inferencia Mamdani"]
        PE["pertenencia.py<br/>trapecio y triángulo"]
        PA["parametros.py<br/>unidades, rutas, síntomas, umbrales"]
    end

    subgraph DATOS["Datos"]
        CSV[("data/flota_ficticia.csv")]
        ARCH[("CSV o Excel del usuario")]
        XLSX[("Excel exportado: cola y plan")]
    end

    subgraph INFRA["Despliegue"]
        GH["GitHub: repo público"]
        GA["GitHub Actions: pytest en cada push"]
        SC["Streamlit Community Cloud"]
    end

    U --> VU
    U --> VF
    VU --> EV
    VF --> FL
    FL --> EV
    CSV --> VF
    ARCH --> VF
    VF --> XLSX
    EV --> SI
    SI --> RD
    SI --> DF
    DF --> PE
    PA -.-> FL
    PA -.-> SI
    PA -.-> RD
    PA -.-> EV
    GH --> GA
    GH --> SC
    SC -- sirve la app --> U
```

## Impacto esperado

- **Menos unidades fuera de operación sin necesidad.** Una unidad que ya no debe bajar la sierra todavía puede trabajar en ruta urbana. Para una flota del tamaño de la de Traxión (más de 10 mil unidades), mantener aunque sea una pequeña fracción de unidades en operación con la ruta adecuada es capacidad recuperada.
- **Menos riesgo en rutas exigentes.** Las reglas duras impiden que una unidad con falla en un sistema de seguridad salga a sierra, sin depender de que alguien lo recuerde.
- **Decisiones con información incompleta.** El análisis de datos faltantes le dice al jefe de mantenimiento si puede decidir ya o qué dato debe conseguir primero.

Supuesto: una parte de las fallas mecánicas da señales previas (síntomas o códigos) que hoy no se usan de forma sistemática. No lo hemos validado con datos reales.

## Limitaciones

- Todos los parámetros (intervalos de servicio, km por viaje, factores de desgaste, pesos de síntomas, umbrales) son **estimaciones**, no están calibrados con datos históricos de taller ni con mecánicos.
- La simulación supone que los síntomas **no empeoran** con cada viaje. En la realidad suelen empeorar, así que el número de viajes es un máximo optimista; por eso el umbral de intervención está en 65 y no más alto.
- No se conecta a telemetría ni a ningún sistema de Traxión: los datos se capturan a mano o se suben en CSV/Excel.
- No hay base de datos, usuarios ni historial de evaluaciones.
- No usa un modelo de lenguaje: la decisión queda en reglas auditables. Interpretar reportes en texto libre del operador con un LLM quedaría como trabajo futuro.

## Camino a producción

1. Calibrar conjuntos difusos, reglas y parámetros con mecánicos y con el historial de órdenes de taller.
2. Leer km, códigos J1939 y viajes directamente de la plataforma de telemetría.
3. Guardar cada evaluación para medir si las predicciones de viajes restantes se cumplen.
4. Autenticación por base de operación y parámetros propios para cada una.

## Bitácora de IA

Ver [`docs/bitacora_ia.md`](docs/bitacora_ia.md).
