// Комментарии к подборке.
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, formatDate, type Comment } from '../api'
import { useAuth } from '../auth'
import ModerationButtons from './ModerationButtons'
import ReportButton from './ReportButton'

export default function Comments({ slug }: { slug: string }) {
  const { user } = useAuth()
  const [comments, setComments] = useState<Comment[]>([])
  const [error, setError] = useState('')
  const url = `/collections/${slug}/comments`

  const load = useCallback(
    () =>
      api<Comment[]>(url)
        .then(setComments)
        .catch((e: Error) => setError(e.message)),
    [url],
  )

  useEffect(() => {
    load()
  }, [load])

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    setError('')
    try {
      const comment = await api<Comment>(url, 'POST', Object.fromEntries(new FormData(form)))
      setComments((list) => [...list, comment])
      form.reset()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function remove(id: number) {
    if (!window.confirm('Удалить комментарий?')) return
    try {
      await api(`/comments/${id}`, 'DELETE')
      setComments((list) => list.filter((c) => c.id !== id))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <section className="space-y-3">
      <h2 className="text-xl font-bold">Комментарии ({comments.length})</h2>
      <ul className="space-y-2">
        {comments.map((c) => (
          <li key={c.id} className="rounded-lg border border-stone-200 bg-white p-3 break-words">
            <p className="text-sm text-stone-500">
              <Link to={`/users/${c.author.username}`} className="text-indigo-600">
                {c.author.display_name}
              </Link>{' '}
              · {formatDate(c.created_at)}
              {c.is_hidden && ' · скрыт модератором'}
            </p>
            <p className="whitespace-pre-line">{c.text}</p>
            {user?.id === c.author.id ? (
              <button
                type="button"
                className="cursor-pointer text-sm text-red-600"
                onClick={() => remove(c.id)}
              >
                Удалить
              </button>
            ) : (
              user && <ReportButton target={{ comment_id: c.id }} />
            )}
            {user?.role === 'admin' && (
              <ModerationButtons
                path={`/admin/comments/${c.id}`}
                hidden={c.is_hidden}
                name="комментарий"
                onDone={load}
              />
            )}
          </li>
        ))}
      </ul>
      {error && <p className="text-red-600">{error}</p>}
      {user ? (
        <form onSubmit={add} className="space-y-2">
          <textarea
            name="text"
            required
            maxLength={1000}
            aria-label="Текст комментария"
            placeholder="Ваш комментарий"
            className="input"
          />
          <button className="button">Отправить</button>
        </form>
      ) : (
        <p>
          <Link to="/login" className="text-indigo-600">
            Войдите
          </Link>
          , чтобы оставить комментарий.
        </p>
      )}
    </section>
  )
}
