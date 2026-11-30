// Главная: ленты подборок.
import { useEffect, useState } from 'react'
import { api, type Collection } from '../api'
import { useAuth } from '../auth'
import CollectionGrid from '../components/CollectionGrid'

const PAGE_SIZE = 24 // совпадает с размером страницы на сервере

const FEEDS = {
  following: 'Подписки',
  recommended: 'Рекомендации',
  public: 'Все новые',
}

type Kind = keyof typeof FEEDS

export default function HomePage() {
  const { user } = useAuth()
  const [kind, setKind] = useState<Kind>(user ? 'following' : 'public')
  const current = user ? kind : 'public' // гостю доступна только общая лента

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Подборки</h1>
      {user && (
        <div className="flex flex-wrap gap-2">
          {(Object.keys(FEEDS) as Kind[]).map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={current === value}
              className={current === value ? 'button' : 'button-light'}
              onClick={() => setKind(value)}
            >
              {FEEDS[value]}
            </button>
          ))}
        </div>
      )}
      <Feed key={current} kind={current} />
    </div>
  )
}

function Feed({ kind }: { kind: Kind }) {
  const [pages, setPages] = useState<Collection[][]>([])
  const [page, setPage] = useState(1)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api<Collection[]>(`/feed?kind=${kind}&page=${page}`)
      .then((found) => {
        if (!active) return
        setPages((list) => {
          const next = [...list]
          next[page - 1] = found
          return next
        })
      })
      .catch((e: Error) => active && setError(e.message))
    return () => {
      active = false
    }
  }, [kind, page])

  if (error) return <p className="text-red-600">{error}</p>
  if (!pages.length) return <p>Загрузка…</p>

  const empty =
    kind === 'following'
      ? 'Подпишитесь на авторов, и их подборки появятся здесь.'
      : 'Подборок пока нет.'

  return (
    <>
      <CollectionGrid collections={pages.flat()} empty={empty} />
      {pages[page - 1]?.length === PAGE_SIZE && (
        <button type="button" className="button-light" onClick={() => setPage(page + 1)}>
          Показать ещё
        </button>
      )}
    </>
  )
}
