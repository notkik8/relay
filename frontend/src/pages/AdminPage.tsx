// Панель администратора.
import { useState } from 'react'
import Log from '../components/admin/Log'
import Reports from '../components/admin/Reports'
import Statistics from '../components/admin/Statistics'
import Users from '../components/admin/Users'

const SECTIONS = {
  stats: ['Статистика', Statistics],
  users: ['Пользователи', Users],
  reports: ['Жалобы', Reports],
  log: ['Журнал', Log],
} as const

type Section = keyof typeof SECTIONS

export default function AdminPage() {
  const [section, setSection] = useState<Section>('stats')
  const Content = SECTIONS[section][1]

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Админ-панель</h1>
      <div className="flex flex-wrap gap-2">
        {(Object.keys(SECTIONS) as Section[]).map((key) => (
          <button
            key={key}
            type="button"
            aria-pressed={section === key}
            className={section === key ? 'button' : 'button-light'}
            onClick={() => setSection(key)}
          >
            {SECTIONS[key][0]}
          </button>
        ))}
      </div>
      <Content />
    </div>
  )
}
