// Список пользователей и сведения о выбранном.
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  askReason,
  formatDate,
  VISIBILITY,
  type AdminUser,
  type AdminUserPage,
} from '../../api'
import { useLoad } from './useLoad'

export default function Users() {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<number | null>(null)
  const { data, error, load } = useLoad<AdminUser[]>(
    `/admin/users?q=${encodeURIComponent(query)}&page=${page}`,
  )

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setQuery(new FormData(event.currentTarget).get('q') as string)
    setPage(1)
  }

  return (
    <div className="space-y-3">
      <form onSubmit={search} className="flex max-w-md gap-2">
        <input
          name="q"
          maxLength={100}
          aria-label="Имя или почта"
          placeholder="Имя или почта"
          className="input"
        />
        <button className="button">Найти</button>
      </form>
      {selected !== null && (
        <UserDetails
          key={selected}
          id={selected}
          onChange={load}
          onClose={() => setSelected(null)}
        />
      )}
      {error && <p className="text-red-600">{error}</p>}
      <div className="overflow-x-auto">
        <table className="w-full border border-stone-200 bg-white text-left text-sm">
          <thead>
            <tr className="border-b border-stone-200">
              {['ID', 'Пользователь', 'Почта', 'Роль', 'Статус', ''].map((title, i) => (
                <th key={i} className="p-2">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data?.map((u) => (
              <tr key={u.id} className="border-b border-stone-200">
                <td className="p-2">{u.id}</td>
                <td className="p-2">@{u.username}</td>
                <td className="p-2">{u.email}</td>
                <td className="p-2">{u.role === 'admin' ? 'Администратор' : 'Пользователь'}</td>
                <td className="p-2">{u.is_blocked ? 'Заблокирован' : 'Активен'}</td>
                <td className="p-2">
                  <button type="button" className="button-light" onClick={() => setSelected(u.id)}>
                    Подробнее
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex gap-2">
        <button
          type="button"
          className="button-light"
          disabled={page === 1}
          onClick={() => setPage(page - 1)}
        >
          Назад
        </button>
        <button
          type="button"
          className="button-light"
          disabled={data?.length !== 50}
          onClick={() => setPage(page + 1)}
        >
          Дальше
        </button>
      </div>
    </div>
  )
}

type DetailsProps = { id: number; onChange: () => void; onClose: () => void }

function UserDetails({ id, onChange, onClose }: DetailsProps) {
  const { data, error, load } = useLoad<AdminUserPage>(`/admin/users/${id}`)
  if (error) return <p className="text-red-600">{error}</p>
  if (!data) return <p>Загрузка…</p>

  async function run(request: () => Promise<unknown>, deleted = false) {
    try {
      await request()
      onChange()
      if (deleted) onClose()
      else await load()
    } catch (e) {
      window.alert((e as Error).message)
    }
  }

  function block() {
    const body = askReason('Причина блокировки')
    if (body) run(() => api(`/admin/users/${id}/block`, 'POST', body))
  }

  function remove() {
    const body = askReason(
      `Причина удаления. Учётная запись @${data!.username} и все её данные будут удалены.`,
    )
    if (body) run(() => api(`/admin/users/${id}/delete`, 'POST', body), true)
  }

  return (
    <section className="space-y-2 rounded-xl border border-stone-200 bg-white p-4 break-words">
      <h2 className="font-semibold">
        {data.display_name} (@{data.username})
      </h2>
      <p className="text-sm">
        {data.email} · с {formatDate(data.created_at)}
      </p>
      <p className="text-sm">{data.bio}</p>
      <p className="text-sm">
        Подписчиков: {data.followers_count} · комментариев: {data.comments_count} · жалоб на
        контент: {data.reports_count}
      </p>
      {data.is_blocked && <p className="text-sm text-red-600">Блокировка: {data.block_reason}</p>}
      <ul className="list-inside list-disc text-sm">
        {data.collections.map((c) => (
          <li key={c.slug}>
            <Link to={`/c/${c.slug}`} className="text-indigo-600">
              {c.title}
            </Link>{' '}
            · {VISIBILITY[c.visibility]}
            {c.is_hidden && ' · скрыта'}
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap gap-2">
        {data.role !== 'admin' && (
          <>
            {data.is_blocked ? (
              <button
                type="button"
                className="button-light"
                onClick={() => run(() => api(`/admin/users/${id}/block`, 'DELETE'))}
              >
                Разблокировать
              </button>
            ) : (
              <button type="button" className="button-light" onClick={block}>
                Заблокировать
              </button>
            )}
            <button type="button" className="button-light text-red-600" onClick={remove}>
              Удалить учётную запись
            </button>
          </>
        )}
        <button type="button" className="button-light" onClick={onClose}>
          Закрыть
        </button>
      </div>
    </section>
  )
}
