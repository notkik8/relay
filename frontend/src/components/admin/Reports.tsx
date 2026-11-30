// Жалобы: просмотр и обработка.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, formatDate, type AdminReport } from '../../api'
import ModerationButtons from '../ModerationButtons'
import { useLoad } from './useLoad'

const STATUSES = { open: 'Новые', resolved: 'Принятые', rejected: 'Отклонённые' }

export default function Reports() {
  const [status, setStatus] = useState<AdminReport['status']>('open')
  const { data, error, load } = useLoad<AdminReport[]>(`/admin/reports?status=${status}`)

  async function process(id: number, verdict: AdminReport['status']) {
    try {
      await api(`/admin/reports/${id}`, 'POST', { status: verdict })
      await load()
    } catch (e) {
      window.alert((e as Error).message)
    }
  }

  return (
    <div className="space-y-3">
      <select
        aria-label="Статус жалоб"
        value={status}
        onChange={(e) => setStatus(e.target.value as AdminReport['status'])}
        className="input w-auto"
      >
        {Object.entries(STATUSES).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      {error && <p className="text-red-600">{error}</p>}
      {data?.length === 0 && <p className="text-stone-500">Жалоб нет.</p>}
      <ul className="space-y-2">
        {data?.map((r) => (
          <li key={r.id} className="space-y-2 rounded-lg border border-stone-200 bg-white p-3">
            <p className="text-sm text-stone-500">
              №{r.id} · от @{r.reporter} · {formatDate(r.created_at)}
            </p>
            <p className="break-words">Причина: {r.reason}</p>
            {r.collection_slug ? (
              <p className="break-words">
                {r.comment_id ? 'Комментарий' : 'Подборка'} @{r.author}
                {' в '}
                <Link to={`/c/${r.collection_slug}`} className="text-indigo-600">
                  {r.collection_title}
                </Link>
                {r.comment_text && `: «${r.comment_text}»`}
              </p>
            ) : (
              <p className="text-stone-500">Объект жалобы уже удалён.</p>
            )}
            {r.comment_id ? (
              <ModerationButtons
                path={`/admin/comments/${r.comment_id}`}
                hidden={r.comment_hidden}
                name="комментарий"
                onDone={load}
              />
            ) : (
              r.collection_slug && (
                <ModerationButtons
                  path={`/admin/collections/${r.collection_slug}`}
                  hidden={r.collection_hidden}
                  name="подборку"
                  onDone={load}
                />
              )
            )}
            {r.status === 'open' && (
              <div className="flex flex-wrap gap-2">
                <button type="button" className="button" onClick={() => process(r.id, 'resolved')}>
                  Принять
                </button>
                <button
                  type="button"
                  className="button-light"
                  onClick={() => process(r.id, 'rejected')}
                >
                  Отклонить
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
