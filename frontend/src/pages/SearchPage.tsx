// Результаты поиска подборок, пользователей и тегов.
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type SearchResult } from '../api'
import Avatar from '../components/Avatar'
import CollectionGrid from '../components/CollectionGrid'

export default function SearchPage() {
  const [params] = useSearchParams()
  const query = params.get('q')?.trim() ?? ''
  if (!query) return <p>Введите запрос в строке поиска.</p>
  return <Results key={query} query={query} />
}

function Results({ query }: { query: string }) {
  const [result, setResult] = useState<SearchResult | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api<SearchResult>(`/search?q=${encodeURIComponent(query)}`)
      .then(setResult)
      .catch((e: Error) => setError(e.message))
  }, [query])

  if (error) return <p className="text-red-600">{error}</p>
  if (!result) return <p>Поиск…</p>

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold break-words">Поиск: {query}</h1>
      {result.tags.length > 0 && (
        <section className="space-y-2">
          <h2 className="font-semibold">Теги</h2>
          <p className="flex flex-wrap gap-2">
            {result.tags.map((t) => (
              <Link key={t.name} to={`/search?q=${encodeURIComponent(t.name)}`} className="tag">
                #{t.name} ({t.collections_count})
              </Link>
            ))}
          </p>
        </section>
      )}
      {result.users.length > 0 && (
        <section className="space-y-2">
          <h2 className="font-semibold">Пользователи</h2>
          <ul className="flex flex-wrap gap-4">
            {result.users.map((u) => (
              <li key={u.id}>
                <Link to={`/users/${u.username}`} className="flex items-center gap-2">
                  <Avatar user={u} />
                  <span>
                    {u.display_name}
                    <br />
                    <span className="text-sm text-stone-500">@{u.username}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      <section className="space-y-2">
        <h2 className="font-semibold">Подборки</h2>
        <CollectionGrid collections={result.collections} empty="Подборки не найдены." />
      </section>
    </div>
  )
}
