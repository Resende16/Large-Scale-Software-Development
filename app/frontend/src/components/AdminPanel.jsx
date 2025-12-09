import React, { useState } from 'react'

export default function AdminPanel() {
  const [status, setStatus] = useState('Pronto')

  async function analyzeAll() {
    setStatus('Analisando...')
    try {
      // Ajuste a URL se o backend expuser outra rota/porta
      const res = await fetch('/api/analyzeAll', { method: 'POST' })
      if (!res.ok) throw new Error(`${res.status}`)
      const data = await res.json()
      setStatus(`Análise concluída: ${data.message || 'OK'}`)
    } catch (e) {
      setStatus(`Erro: ${e.message}`)
    }
  }

  async function removeSpam() {
    setStatus('Removendo spam...')
    try {
      const res = await fetch('/api/removeSpam', { method: 'POST' })
      if (!res.ok) throw new Error(`${res.status}`)
      const data = await res.json()
      setStatus(`Remoção concluída: ${data.message || 'OK'}`)
    } catch (e) {
      setStatus(`Erro: ${e.message}`)
    }
  }

  return (
    <section className="admin-panel">
      <div className="controls">
        <button id="analyzeAll" onClick={analyzeAll}>Analisar Tudo</button>
        <button id="removeSpam" onClick={removeSpam}>Remover Spam</button>
      </div>
      <div className="status">Status: {status}</div>
    </section>
  )
}
