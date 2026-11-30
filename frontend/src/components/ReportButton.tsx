// Жалоба на подборку или комментарий.
import { useState } from 'react'
import { api } from '../api'

export default function ReportButton({ target }: { target: object }) {
  const [sent, setSent] = useState(false)

  async function report() {
    const reason = window.prompt('Причина жалобы')?.trim()
    if (!reason) return
    try {
      await api('/reports', 'POST', { ...target, reason: reason.slice(0, 500) })
      setSent(true)
    } catch (e) {
      window.alert((e as Error).message)
    }
  }

  if (sent) return <span className="text-sm text-stone-500">Жалоба отправлена</span>
  return (
    <button type="button" className="cursor-pointer text-sm text-stone-500" onClick={report}>
      Пожаловаться
    </button>
  )
}
