// Результаты операций модерации.
import { formatDate, type LogEntry } from '../../api'
import { useLoad } from './useLoad'

export default function Log() {
  const { data, error } = useLoad<LogEntry[]>('/admin/log')
  if (error) return <p className="text-red-600">{error}</p>
  if (!data) return <p>Загрузка…</p>
  if (!data.length) return <p className="text-stone-500">Действий пока не было.</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full border border-stone-200 bg-white text-left text-sm">
        <thead>
          <tr className="border-b border-stone-200">
            {['Когда', 'Кто', 'Действие', 'Объект', 'Причина'].map((title) => (
              <th key={title} className="p-2">
                {title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {data.map((e) => (
            <tr key={e.id} className="border-b border-stone-200 align-top">
              <td className="p-2 whitespace-nowrap">{formatDate(e.created_at)}</td>
              <td className="p-2">{e.admin ? `@${e.admin}` : '—'}</td>
              <td className="p-2">{e.action}</td>
              <td className="p-2">{e.target}</td>
              <td className="p-2">{e.reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
