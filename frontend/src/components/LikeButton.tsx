// Лайк подборки или элемента. Гостя отправляет на страницу входа.
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type Like } from '../api'
import { useAuth } from '../auth'

type Props = {
  path: string
  liked: boolean
  count: number
  onChange: (like: Like) => void
}

export default function LikeButton({ path, liked, count, onChange }: Props) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)

  async function toggle() {
    if (!user) return navigate('/login')
    setBusy(true)
    try {
      onChange(await api<Like>(path, liked ? 'DELETE' : 'PUT'))
    } catch (e) {
      window.alert((e as Error).message)
    }
    setBusy(false)
  }

  return (
    <button
      type="button"
      className={`button-light ${liked ? 'text-rose-600' : ''}`}
      aria-pressed={liked}
      aria-label={`Нравится: ${count}`}
      disabled={busy}
      onClick={toggle}
    >
      {liked ? '♥' : '♡'} {count}
    </button>
  )
}
