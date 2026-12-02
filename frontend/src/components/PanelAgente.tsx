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
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setResult(null)
    setError('')
    if (!message.trim() || (review.trim() && review.trim().length < 3)) {
      setError('Escribe una solicitud. Si adjuntas una reseña, debe tener al menos 3 caracteres.')
      return
    }
    setBusy(true)
    try {
      const response = await fetch('/api/v1/agent', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: message.trim(), review: review.trim() || null }),
      })
      if (!response.ok) throw new Error(`No se pudo completar la consulta (${response.status}).`)
      setResult(await response.json() as AgentResponse)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error de conexión.')
    } finally { setBusy(false) }
  }

  return <section className="card border-0 shadow-sm my-4" aria-labelledby="agent-title">
    <div className="card-body p-4">
      <h2 id="agent-title" className="h5">Agente IA de reseñas</h2>
      <p className="text-secondary">Solicita un análisis o pregunta por el funcionamiento del clasificador.</p>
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
          <details><summary>Registro de ejecución · {result.route ?? 'sin ruta'}</summary>
            <p className="small text-break">ID: {result.run_id}</p>
            <pre className="small overflow-auto bg-light p-2">{JSON.stringify(result.trace, null, 2)}</pre>
          </details>
        </div>}
      </div>
    </div>
  </section>
}
