import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, formatDate, type Notification } from '../api'

const TEXT: Record<Notification['type'], string> = {
  follow: 'подписался(-ась) на вас',
  like: 'оценил(а) вашу подборку',
  comment: 'оставил(а) комментарий',
  invite: 'пригласил(а) вас в соавторы',
}

export default function NotificationsPage() {
  const [list, setList] = useState<Notification[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api<Notification[]>('/notifications')
      .then(async (found) => {
        setList(found)
        // Открытая страница отмечает уведомления прочитанными.
        await api('/notifications/read', 'POST')
        window.dispatchEvent(new Event('notifications-read'))
      })
      .catch((e: Error) => setError(e.message))
  }, [])

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Уведомления</h1>
      {error && <p className="text-red-600">{error}</p>}
      {list?.length === 0 && <p className="text-stone-500">Уведомлений пока нет.</p>}
      <ul className="space-y-2">
        {list?.map((n) => (
          <li
            key={n.id}
            className={`rounded-lg border p-3 break-words ${
              n.is_read ? 'border-stone-200 bg-white' : 'border-indigo-200 bg-indigo-50'
            }`}
          >
            <Link to={`/users/${n.actor.username}`} className="text-indigo-600">
              {n.actor.display_name}
            </Link>{' '}
            {TEXT[n.type]}
            {n.collection_slug && (
              <>
                {': '}
                <Link to={`/c/${n.collection_slug}`} className="text-indigo-600">
                  {n.collection_title}
                </Link>
              </>
            )}
            <p className="text-sm text-stone-500">{formatDate(n.created_at)}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}
