import type { Stats } from '../../api'
import { useLoad } from './useLoad'

const LABELS: Record<keyof Stats, string> = {
  users: 'Пользователей',
  blocked_users: 'Заблокировано',
  collections: 'Подборок',
  tracks: 'Треков',
  movies: 'Фильмов',
  images: 'Изображений',
  comments: 'Комментариев',
  open_reports: 'Новых жалоб',
}

export default function Statistics() {
  const { data, error } = useLoad<Stats>('/admin/stats')
  if (error) return <p className="text-red-600">{error}</p>
  if (!data) return <p>Загрузка…</p>
  return (
    <table className="w-full max-w-sm border border-stone-200 bg-white">
      <tbody>
        {(Object.keys(LABELS) as (keyof Stats)[]).map((key) => (
          <tr key={key} className="border-b border-stone-200">
            <th className="p-2 text-left font-normal">{LABELS[key]}</th>
            <td className="p-2 text-right font-semibold">{data[key]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
