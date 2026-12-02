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
- Registro JSON en la respuesta y mediante logging: ID, ruta, fases, herramienta, resultado, clase del error. No se registran credenciales ni texto original; guardar el cuerpo de solicitud por separado para reproducir cada caso. No introducir datos personales. Un proveedor remoto recibe la solicitud y la predicción; por defecto se usa un servicio local.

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
| 1 | Analiza: El producto llegó roto. | analyze, herramienta real, puntuación y recomendación | Pendiente | Guardar JSON |
| 2 | ¿Qué significa confianza? | concept, sin predicción | Pendiente | Guardar JSON |
| 3 | Quiero analizar una reseña | clarify, pedir texto | Pendiente | Guardar JSON |
| 4 | ¿Cuál es el clima? | out_of_scope, sin herramienta | Pendiente | Guardar JSON |
| 5 | Analiza / Llegó roto; clasificador no disponible | prediction_error, sin estrellas | Pendiente | Guardar JSON |

Ejecución unitaria aislada realizada durante la preparación: 9 aprobadas, 1 omitida. Ver EVIDENCIA_UNITARIA.txt con las trazas observadas de los cinco escenarios usando dobles. La integración con el pipeline y LLM reales y la compilación de React no se han verificado en este entorno.

Para el caso 5 usar un entorno de pruebas aislado con model_service.is_model_loaded simulado a False (la prueba automatizada ya lo hace); no eliminar el artefacto del repositorio. Registrar entrada, esperado, observado y traza para los cinco casos; no confundir los resultados simulados con evidencia real. Verificar además que la respuesta de /api/v1/predict con el mismo texto coincide con el resultado del agente. Si el modelo no carga, revisar versiones de scikit-learn, recursos NLTK/spaCy y ruta del artefacto original.

## Defensa (máximo 2 minutos, incluidas preguntas)

- 20 s: problema y reutilización del clasificador del primer parcial.
- 35 s: ejecutar análisis de reseña y mostrar estrellas reales y traza (Tool Use).
- 20 s: ejecutar consulta conceptual o incompleta para mostrar Router.
- 15 s: señalar las dos llamadas y el paso del resultado (Prompt Chaining), límites y errores.
- 30 s: preguntas del docente.

## Declaración de IA y autoría

ChatGPT (OpenAI) asistió en la revisión, diseño, generación del código, pruebas automatizadas y documentación inicial. Los commits deben reflejar las contribuciones reales; la estudiante debe revisar, ejecutar, comprender y adaptar el código y presentar únicamente evidencias observadas. Las pruebas con el LLM real y el modelo original, así como las decisiones finales de entrega, requieren validación individual. No se declara una ejecución real que no haya ocurrido.
