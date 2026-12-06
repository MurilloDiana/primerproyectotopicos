import { useState } from 'react'
import type { FormEvent } from 'react'
import type { PredictResponse } from '../services/reviews'

type AgentResponse = {
  run_id: string
  route: string | null
  status: string
  message: string
  prediction: PredictResponse | null
  trace: Record<string, unknown>[]
}

export default function PanelAgente() {
  const [message, setMessage] = useState('')
  const [review, setReview] = useState('')
  const [result, setResult] = useState<AgentResponse | null>(null)
  const [executedRequest, setExecutedRequest] = useState<{message: string; review: string | null} | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const examples = [
    { label: 'Analizar reseña', message: 'Analiza esta reseña y recomienda una acción de atención al cliente.', review: 'El producto llegó roto y no funciona.' },
    { label: 'Reseña positiva', message: 'Analiza esta reseña y recomienda una acción.', review: 'Excelente producto, funciona perfectamente y llegó a tiempo.' },
    { label: 'Consultar concepto', message: '¿Qué significa la confianza del clasificador?', review: '' },
    { label: 'Pedir aclaración', message: 'Quiero analizar una reseña.', review: '' },
    { label: 'Fuera de alcance', message: '¿Cuál es el clima de hoy?', review: '' },
  ]

  function exportEvidence() {
    if (!result || !executedRequest) return
    const blob = new Blob([JSON.stringify({ exported_at: new Date().toISOString(), request: executedRequest, response: result }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `agent-evidence-${result.run_id}.json`
    link.click()
    URL.revokeObjectURL(url)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setResult(null)
    setError('')
    if (!message.trim() || (review.trim() && review.trim().length < 3)) {
      setError('Escribe una solicitud. Si adjuntas una reseña, debe tener al menos 3 caracteres.')
      return
    }
    const payload = { message: message.trim(), review: review.trim() || null }
    setExecutedRequest(payload)
    setBusy(true)
    try {
      const response = await fetch('/api/v1/agent', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!response.ok) throw new Error(`No se pudo completar la consulta (${response.status}).`)
      setResult(await response.json() as AgentResponse)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error de conexión.')
    } finally { setBusy(false) }
  }

  const patterns = result?.trace.find(e => e.step === 'patterns')
  const metrics = result?.trace.find(e => e.step === 'metrics')
  const attempted = Array.isArray(patterns?.executed) ? patterns.executed : []
  const completed = Array.isArray(patterns?.completed) ? patterns.completed : []
  const labels = [
    ['router_specialist', '07 — Router y especialistas'],
    ['tool_use', '01 — Tool Use'],
    ['prompt_chaining', '04 — Prompt Chaining'],
  ]

  return <section className="card border-0 shadow-sm my-4" aria-labelledby="agent-title">
    <div className="card-body p-4">
      <h2 id="agent-title" className="h5">Agente IA de reseñas</h2>
      <p className="text-secondary">Solicita un análisis o pregunta por el funcionamiento del clasificador.</p>
      <div className="d-flex flex-wrap gap-2 mb-3" aria-label="Ejemplos para la demostración">
        {examples.map(example => <button key={example.label} type="button" className="btn btn-outline-secondary btn-sm" disabled={busy}
          onClick={() => { setMessage(example.message); setReview(example.review); setResult(null); setError('') }}>{example.label}</button>)}
      </div>
      <form onSubmit={submit}>
        <label htmlFor="agent-message" className="form-label">Solicitud</label>
        <textarea id="agent-message" className="form-control mb-3" rows={3} required maxLength={5000}
          value={message} onChange={e => setMessage(e.target.value)} disabled={busy}
          placeholder="Analiza esta reseña y recomienda cómo responder al cliente." />
        <label htmlFor="agent-review" className="form-label">Reseña (opcional)</label>
        <textarea id="agent-review" className="form-control mb-3" rows={3} maxLength={5000}
          value={review} onChange={e => setReview(e.target.value)} disabled={busy} />
        <button type="submit" className="btn btn-primary" disabled={busy}>{busy ? 'Consultando…' : 'Consultar agente'}</button>
      </form>
      <div aria-live="polite" aria-busy={busy}>
        {error && <p className="alert alert-danger mt-3">{error}</p>}
        {result && <div className="mt-3">
          <p className={result.status === 'ok' ? 'alert alert-info' : 'alert alert-warning'}>{result.message}</p>
          {result.prediction && <div className="border rounded p-3 mb-3">
            <h3 className="h6">Resultado original del clasificador</h3>
            <p>{result.prediction.prediction.stars} de 5 estrellas · confianza {(result.prediction.prediction.confidence * 100).toFixed(1)} %</p>
            <p className="small mb-2">Modelo: {result.prediction.model.name}</p>
            {Object.entries(result.prediction.prediction.probabilities).sort(([a], [b]) => Number(a) - Number(b)).map(([star, p]) =>
              <p key={star} className="small mb-1">{star} estrellas: {(p * 100).toFixed(1)} %</p>)}
          </div>}
          <section className="border rounded p-3 mb-3" aria-label="Patrones agénticos">
            <h3 className="h6">Patrones agénticos</h3>
            <ul className="list-group list-group-flush">
              {labels.map(([key, label]) => <li key={key} className="list-group-item d-flex justify-content-between align-items-center">
                {label}
                <span className={completed.includes(key) ? 'badge text-bg-success' : attempted.includes(key) ? 'badge text-bg-warning' : 'badge text-bg-secondary'}>
                  {completed.includes(key) ? 'Completado' : attempted.includes(key) ? 'Intentado' : 'No utilizado'}
                </span>
              </li>)}
            </ul>
            {metrics && <p className="small mt-3 mb-0">
              LLM: {String(metrics.llm_calls)}/2 · Herramientas: {String(metrics.prediction_calls)}/1 · Duración: {String(metrics.duration_ms)} ms
            </p>}
            <p className="small mb-0">Estado: {result.status}</p>
          </section>
          <details><summary>Registro de ejecución · {result.route ?? 'sin ruta'}</summary>
            <p className="small text-break">ID: {result.run_id}</p>
            <pre className="small overflow-auto bg-light p-2">{JSON.stringify(result.trace, null, 2)}</pre>
          </details>
          <button type="button" className="btn btn-outline-primary btn-sm mt-2" onClick={exportEvidence}>Exportar evidencia JSON</button>
        </div>}
      </div>
    </div>
  </section>
}
