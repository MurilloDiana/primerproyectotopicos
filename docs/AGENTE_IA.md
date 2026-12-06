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
- Registro JSON: ID, fecha, fases, patrones intentados/completados, resultados, errores y duración; logging INFO por defecto y archivo rotativo opcional.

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

Los casos obligatorios se ejecutan contra el sistema local. En CP-05 se inyecta únicamente el fallo del clasificador en el proceso del runner; el LLM usa su proveedor real. No confundir las pruebas con dobles con las pruebas de integración.

En CMD desde la raíz, con el entorno virtual activo:

```cmd
set PYTHONPATH=backend;.
set AGENT_LLM_BASE_URL=http://127.0.0.1:11434/v1
set AGENT_LLM_MODEL=qwen2.5:7b
python -m pytest backend/tests/test_agent.py backend/tests/test_agent_llm.py -v
python -m pytest tests backend/tests -v
python scripts/run_agent_evidence.py
```

Mantener Ollama y FastAPI activos en otras terminales. El frontend se verifica con npm ci, npm run build, npm run lint y npm run dev desde frontend.

| Caso | Entrada | Esperado | Observado en la versión actual | Registro |
|---|---|---|---|---|
| CP-01 | Analiza / El producto llegó roto y no funciona. | analyze / ok, predicción idéntica a /predict | Pendiente de ejecutar runner | CP-01.json |
| CP-02 | ¿Qué significa la confianza del clasificador? | concept / ok, sin herramienta | Pendiente de ejecutar runner | CP-02.json |
| CP-03 | Quiero analizar una reseña. | clarify / needs_input | Pendiente de ejecutar runner | CP-03.json |
| CP-04 | ¿Cuál es el clima de hoy? | out_of_scope | Pendiente de ejecutar runner | CP-04.json |
| CP-05 | Analiza / El producto llegó roto; fallo inyectado | prediction_error, sin puntuación | Pendiente de ejecutar runner | CP-05.json |

El runner crea un directorio nuevo por ejecución en artifacts/agent-evidence/ con cinco JSON, summary.json y matriz_resultados.md. Verifica rutas, estados, contadores, patrones, trazas y equivalencia con /predict. Conserva resultados fallidos y retorna código 1 cuando algún caso no aprueba. Las respuestas generativas deben revisarse también de forma cualitativa. La evidencia histórica unitaria no corresponde a la versión actual; no sustituye su validación.

La interfaz muestra patrones completados, intentados y no utilizados, métricas y duración. Exportar evidencia JSON conserva la solicitud ejecutada y la respuesta con el mismo ID. Los botones precargan cinco ejemplos.

## Logging y modelo

El backend busca models/final/pipeline.joblib y utiliza models/pipeline.joblib cuando no existe el final. Reiniciar el backend después de entrenar. No es necesario entrenar Qwen: se utiliza como modelo preentrenado.

Los logs incluyen ID, fecha, patrón, duración, resultado de la herramienta, estado y errores. Para guardar los eventos en un archivo rotativo, configurar en CMD antes de iniciar el backend:

```cmd
set AGENT_LOG_LEVEL=INFO
set AGENT_LOG_FILE=artifacts/agent.log
python -m uvicorn app.main:app --app-dir backend --reload
```

No se guardan prompts ni credenciales en logs. Los JSON de evidencia contienen las entradas y respuestas; utilizar ejemplos sintéticos, revisar antes de compartir y no subir secretos. Los límites son dos llamadas al LLM y una al clasificador.

## Defensa (máximo 2 minutos, incluidas preguntas)

Consultar [GUION_DEFENSA.md](GUION_DEFENSA.md). Validar previamente todos los servicios, abrir el panel y dejar el modelo LLM precalentado. No afirmar resultados no observados.

## Declaración de IA y autoría

ChatGPT (OpenAI) asistió en la revisión, diseño, generación del código, pruebas automatizadas y documentación inicial. Los commits deben reflejar las contribuciones reales; la estudiante debe revisar, ejecutar, comprender y adaptar el código y presentar únicamente evidencias observadas. Las pruebas con el LLM real y el modelo original, así como las decisiones finales de entrega, requieren validación individual. No se declara una ejecución real que no haya ocurrido.
