# Proyecto final: agente de atención de reseñas

Base revisada: `25e6f084591348bfc568d07cef63484e6486ff52` (main).
El objetivo es analizar reseñas en español, presentar estrellas, confianza y probabilidades del clasificador existente y sugerir una acción de atención. No se ejecutan reembolsos ni se altera el modelo.

## Arquitectura y patrones

```mermaid
flowchart TD
    U[React] --> V[FastAPI: validar solicitud]
    V --> R[LLM 1: Router]
    R -->|analyze| T[Tool use: model_service.predict]
    R -->|concept| S[LLM 2: especialista]
    R -->|clarify| C[Solicitar reseña]
    R -->|out_of_scope| O[Fuera de alcance]
    T -->|resultado real| S
    T -->|error| E[Informar fallo]
    S --> F[Respuesta y traza]
    C --> F
    O --> F
    E --> F
```

- **Tool Use:** agent_tools.py valida ReviewRequest y reutiliza model_service.predict. No duplica el pipeline ni asigna estrellas mediante el LLM.
- **Router y especialistas:** agent_service.py usa la salida JSON del LLM para elegir una de cuatro rutas permitidas. La aplicación controla argumentos y herramientas.
- **Prompt Chaining:** el segundo prompt recibe la decisión y el resultado del clasificador; en la ruta conceptual recibe la decisión sin predicción. Las rutas incompleta y fuera de alcance no necesitan segunda llamada.
- Máximo dos llamadas LLM y una predicción por solicitud. Sin reintentos automáticos. Timeout de conexión y lectura. Validación de longitud y de citas extraídas. El LLM no tiene acceso a ejecución de comandos ni herramientas arbitrarias. La respuesta estructurada de predicción se conserva incluso si falla la redacción.
- Registro JSON en la respuesta y mediante logging: ID, ruta, fases, herramienta, resultado, clase del error, patrones ejecutados y conteos de llamadas LLM/predicción. No se registran credenciales ni texto original. El backend configura logging INFO por defecto; `AGENT_LOG_LEVEL` permite ajustar el nivel.

## Instalación

Desde la raíz del repositorio, con Python 3.11 y Node compatibles con la aplicación base:

```bash
python -m venv .venv
# Activar: .venv/Scripts/activate (Windows) o source .venv/bin/activate (Linux/macOS)
python -m pip install -r requirements.txt
python -m spacy download es_core_news_sm
```

El cliente LLM usa httpx, ya incluido en requirements. Instala Ollama y ejecuta `ollama pull qwen2.5:7b`. Verifica que Ollama esté iniciado en 127.0.0.1:11434. La elección evita exigir una API de pago; también se admite un proveedor compatible con Chat Completions y respuesta JSON. Variables de entorno: AGENT_LLM_BASE_URL (por defecto http://127.0.0.1:11434/v1), AGENT_LLM_MODEL (por defecto qwen2.5:7b), AGENT_LLM_API_KEY (opcional, no se guarda en Git). En caso de recursos limitados, seleccionar un modelo compatible más pequeño.

```bash
python -m uvicorn app.main:app --app-dir backend --reload
# Otra terminal
cd frontend
npm ci
npm run dev
```

Abrir la URL de Vite y usar el panel Agente IA de reseñas. API: POST /api/v1/agent con JSON {"message":"Analiza esta reseña", "review":"El producto llegó roto"}. review es opcional; se puede incluir la reseña literalmente en message. En solicitudes válidas el HTTP 200 contiene el estado de negocio ok, needs_input, out_of_scope, prediction_error o llm_error. Entradas inválidas HTTP 422. La interfaz muestra los datos originales del clasificador y la traza expandible.

## Pruebas y evidencias

```bash
python -m pytest backend/tests/test_agent.py -q -s
```

Ejecutar desde la raíz; si el entorno no resuelve app, establecer PYTHONPATH=backend (PowerShell: $env:PYTHONPATH="backend"; Linux/macOS: export PYTHONPATH=backend). Las primeras pruebas usan dobles explícitos para LLM y predicción. La prueba de integración compara con el pipeline original cuando está disponible. No sustituye las pruebas manuales con el LLM real.

| Caso | Entrada | Esperado | Observado en ejecución real | Registro |
|---|---|---|---|---|
| 1 | Analiza: El producto llegó roto. | analyze, herramienta real, puntuación y recomendación | Observado con LLM local y modelo legacy; coincide con `/predict` | JSON del runner |
| 2 | ¿Qué significa confianza? | concept, sin predicción | Observado con LLM local | JSON del runner |
| 3 | Quiero analizar una reseña | clarify, pedir texto | Observado con LLM local | JSON del runner |
| 4 | ¿Cuál es el clima? | out_of_scope, sin herramienta | Observado con LLM local | JSON del runner |
| 5 | Analiza / Llegó roto; clasificador no disponible | prediction_error, sin estrellas | Cubierto unitariamente con clasificador simulado | `EVIDENCIA_UNITARIA.txt` |

`python scripts/run_agent_evidence.py` ejecuta los cuatro escenarios contra un backend activo, exige que el clasificador esté cargado y guarda respuestas JSON observadas en `artifacts/agent-evidence/` (ignorado por Git; permisos privados en sistemas POSIX). La ejecución observada en esta revisión se guardó allí: Ollama local respondió a los casos, `/health` reportó `model_loaded=true` y `model_version=legacy`, y la predicción del agente coincidió con `/api/v1/predict`. Si el backend/LLM no responde o el clasificador no cargó, termina con error y no crea archivo. No usar la salida unitaria en `EVIDENCIA_UNITARIA.txt` como prueba de LLM real: contiene dobles.

La sección de trazas del panel muestra `router_specialist`, `tool_use` y `prompt_chaining`, junto con contadores por ejecución; el botón **Exportar evidencia JSON** descarga solicitud y respuesta observadas. Los botones de ejemplo cargan entradas de análisis, consulta conceptual y aclaración.

El error de predicción se verifica con la prueba unitaria aislada que simula el clasificador no disponible; no eliminar el artefacto para provocar el fallo. No confundir ese resultado simulado con evidencia real. Si el modelo no carga, revisar versiones de scikit-learn, recursos NLTK/spaCy y ruta del artefacto original.

## Defensa (máximo 2 minutos, incluidas preguntas)

- 20 s: problema y reutilización del clasificador del primer parcial.
- 35 s: ejecutar análisis de reseña y mostrar estrellas reales y traza (Tool Use).
- Mostrar la línea de patrones ejecutados y los contadores; exportar el JSON generado por la ejecución.
- 20 s: ejecutar consulta conceptual o incompleta para mostrar Router.
- 15 s: señalar las dos llamadas y el paso del resultado (Prompt Chaining), límites y errores.
- 30 s: preguntas del docente.

## Declaración de IA y autoría

ChatGPT (OpenAI) asistió en la revisión, diseño, generación del código, pruebas automatizadas y documentación inicial. Los commits deben reflejar las contribuciones reales; la estudiante debe revisar, ejecutar, comprender y adaptar el código y presentar únicamente evidencias observadas. Las pruebas con el LLM real y el modelo original, así como las decisiones finales de entrega, requieren validación individual. No se declara una ejecución real que no haya ocurrido.
