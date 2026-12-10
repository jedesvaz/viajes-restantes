# Bitácora de IA

Prompts reales del proyecto, qué nos devolvió la IA (Claude) y qué corregimos o rechazamos.

## Prompt 1: Elegir la idea

**Prompt:** "Dame ideas para desarrollar para este hackathon" (junto con el PDF del kickoff). Después: "¿Usaremos una API key de LLM? Creo que es muy poco tiempo para usar uno" y "¿Puede hacerse algo diferente a un semáforo? Creo que ya está algo visto".

**Qué devolvió:** dos ideas por eje. Para el Eje 3 propuso un triage mecánico donde un LLM interpretaba el reporte del operador y un motor de reglas daba un semáforo de riesgo (verde, amarillo, rojo).

**Qué corregimos:** cambiamos el semáforo por una salida más útil para logística: **cuántos viajes le quedan a la unidad en cada tipo de ruta**. De cuatro alternativas que propuso la IA, recomendaba combinar una "entrevista inteligente" con una matriz de aptitud por ruta; elegimos en cambio combinar el pronóstico de viajes restantes con la matriz por ruta, porque responde la urgencia en el idioma de quien programa los viajes.

**Qué rechazamos:** el LLM. Con menos de un día, agregaba costo, manejo de secretos, latencia y el riesgo de que la app fallara si se acababa el crédito durante la evaluación. La lógica difusa ya es una técnica de IA y deja la decisión en reglas auditables. El LLM quedó como trabajo futuro en el README.

## Prompt 2: Verificar contra el caso del reto

**Prompt:** "¿Podemos responder estas preguntas con esta propuesta?" (con el caso de ejemplo: 82,000 km, código en frenos, vibración al frenar en sierra; ¿mantener, revisar o intervenir?, ¿qué datos faltan?, ¿con qué urgencia?).

**Qué devolvió:** que la matriz de viajes restantes respondía bien la urgencia, pero que faltaba una regla para convertirla en veredicto y que la propuesta **no respondía de verdad "¿qué datos faltan?"**: solo asumía el peor caso sin decir qué dato importaba.

**Qué corregimos:** agregamos un análisis de sensibilidad. Por cada dato faltante, el motor se corre con su peor y su mejor valor; si el veredicto o la urgencia cambian, el dato es decisivo. Para la demo agregamos un segundo caso donde la severidad del código sí cambia la decisión, para que se vea funcionando.

**Qué rechazamos:** dejar los números de riesgo de la respuesta de la IA en el README. Eran ilustrativos; los que reportamos salen del motor y de las pruebas.

## Prompt 3: Construir y calibrar el motor

**Prompt:** "Empecemos a trabajar" (con la arquitectura ya acordada: reglas duras, motor difuso con desgaste, severidad y exigencia, y simulación de viajes).

**Qué devolvió:** el motor difuso con tres conjuntos para el desgaste (al día, próximo, vencido) y su base de reglas.

**Qué corregimos:** al calibrar, una unidad **sin síntomas nunca llegaba al umbral de intervención**, aunque llevara el triple de km de su intervalo de servicio: el riesgo se quedaba en "medio" (45) y la simulación no terminaba. Agregamos el conjunto "muy vencido" y cuatro reglas para que un servicio muy atrasado eleve el riesgo por sí solo.

**Qué rechazamos:** usar `scikit-fuzzy`. Programamos las funciones de pertenencia con NumPy (unas 20 líneas) para evitar dependencias pesadas en el despliegue y poder explicar cada línea. También rechazamos ejecutar `streamlit` directamente en Windows: Smart App Control bloqueaba el ejecutable y lo cambiamos por `python -m streamlit`, que quedó documentado en el README.

## Prompt 4: Llevar la solución a algo usable en el trabajo

**Prompt:** "Quisiera saber si es posible verla en producción. Me gustaría que eso también sea un diferenciador: que los datos usados, los resultados y la forma de desplegarlos sean útiles para una persona que lo necesite en su trabajo."

**Qué devolvió:** cuatro frentes: datos con forma real (tipos de unidad de Traxión, códigos estilo J1939), carga de archivos propios con plantilla, resultados para dos usuarios (cola del taller y plan de asignación exportables a Excel) y prácticas de despliegue (pruebas, GitHub Actions, versiones fijas). También sugería base de datos, autenticación por base de operación e integración con telemetría.

**Qué corregimos:** el workflow de GitHub Actions quedó guardado en `.github/tests.yml` en lugar de `.github/workflows/tests.yml`. GitHub no lo detectaba ("No workflows found") y el PR no mostraba ningún check. Lo movimos con `git mv` y las pruebas empezaron a correr en cada push.

**Qué rechazamos:** la base de datos, la autenticación y la integración con telemetría. No cambian la lógica de decisión y no caben en el tiempo del hackatón; quedaron en la sección "Camino a producción" del README.