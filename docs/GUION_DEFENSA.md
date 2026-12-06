# Defensa individual — agente IA de reseñas

## Demostración (90 segundos + 30 segundos para preguntas)

- 0–20 s: explicar que el clasificador existente estima estrellas y Qwen decide la ruta. No se reentrena Qwen.
- 20–55 s: seleccionar el ejemplo de reseña negativa. Mostrar predicción estructurada real, recomendación, patrones y contadores.
- 55–75 s: seleccionar consulta conceptual o incompleta; señalar que el clasificador no se ejecuta.
- 75–90 s: explicar el límite de dos llamadas LLM y una herramienta, errores y registro exportable.
- 90–120 s: preguntas. Ensayar con el modelo precalentado; si las respuestas son lentas, disponer de evidencia previamente obtenida y comunicar que no es una ejecución en directo.

## Preguntas frecuentes

| Pregunta | Respuesta |
|---|---|
| ¿Por qué es un agente y no un chatbot? | El LLM selecciona una ruta en ejecución y puede activar una herramienta permitida. |
| ¿Dónde está Tool Use? | agent_tools.predict_review invoca model_service.predict. |
| ¿Dónde está Router? | run_agent valida una decisión JSON del primer LLM. |
| ¿Dónde está Prompt Chaining? | El segundo prompt recibe ruta, solicitud y, cuando existe, el resultado estructurado del clasificador. |
| ¿Cómo se evita inventar estrellas? | Las estrellas estructuradas proceden únicamente del clasificador; se comparan con /predict. |
| ¿Puede fallar la recomendación? | Sí, se conserva la predicción y se informa llm_error. |
| ¿Qué sucede si falta la reseña? | La ruta clarify o la validación pide información y no llama al clasificador. |
| ¿Cómo se comprueba el fallo del clasificador? | CP-05 inyecta ese fallo en un proceso aislado, con LLM real. |
| ¿Cómo se controla el alcance? | Lista de rutas, esquema, argumentos validados y número limitado de llamadas. El prompt no garantiza seguridad absoluta. |
| ¿Por qué no RAG? | Es un ejemplo orientativo del examen, no una obligación. |
| ¿Qué se desarrolló con IA? | El asistente colaboró en diseño, código, pruebas y documentación; declarar las contribuciones reales y comprender el código. |

Antes de defender: confirmar los cinco resultados del runner, revisar cualitativamente las respuestas, guardar la matriz, verificar la compilación y practicar la demostración cronometrada.
