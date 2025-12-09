import React from 'react'
import AdminPanel from './components/AdminPanel'

export default function App() {
  return (
    <div className="app">
      <header>
        <h1>Review Moderation</h1>
      </header>
      <main>
        <AdminPanel />
      </main>
    </div>
  )
}