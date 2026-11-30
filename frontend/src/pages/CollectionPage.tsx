// Страница подборки: элементы, фильтры и редактирование.
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  api,
  ITEM_TYPES,
  VISIBILITY,
  type Collection,
  type CollectionPage as Data,
  type Item,
} from '../api'
import { useAuth } from '../auth'
import AddItem from '../components/AddItem'
import Collaborators from '../components/Collaborators'
import CollectionForm from '../components/CollectionForm'
import Comments from '../components/Comments'
import ItemCard from '../components/ItemCard'
import LikeButton from '../components/LikeButton'
import ModerationButtons from '../components/ModerationButtons'
import ReportButton from '../components/ReportButton'

export default function CollectionPage() {
  const { slug } = useParams()
  const { user } = useAuth()
  // При смене адреса или пользователя страница создаётся заново.
  return <CollectionView key={`${slug}-${user?.id}`} slug={slug!} />
}

function CollectionView({ slug }: { slug: string }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [data, setData] = useState<Data | null>(null)
  const [mine, setMine] = useState<Collection[]>([]) // куда можно перенести элемент
  const [editing, setEditing] = useState(false)
  const [type, setType] = useState('')
  const [tag, setTag] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(
    () =>
      api<Data>(`/collections/${slug}`)
        .then(setData)
        .catch((e: Error) => setError(e.message)),
    [slug],
  )

  useEffect(() => {
    load()
    if (user) api<Collection[]>('/collections/mine').then(setMine).catch(() => {})
  }, [load, user])

  if (!data) return <p className={error ? 'text-red-600' : ''}>{error || 'Загрузка…'}</p>

  // Выполняет изменение и перечитывает подборку с сервера.
  async function act(request: () => Promise<unknown>) {
    setError('')
    try {
      await request()
    } catch (e) {
      setError((e as Error).message)
    }
    await load()
  }

  function shift(index: number, step: number) {
    const ids = data!.items.map((i) => i.id)
    ;[ids[index], ids[index + step]] = [ids[index + step], ids[index]]
    act(() => api(`/collections/${slug}/order`, 'PUT', { item_ids: ids }))
  }

  async function remove() {
    if (!window.confirm('Удалить подборку вместе со всеми элементами?')) return
    try {
      await api(`/collections/${slug}`, 'DELETE')
      navigate('/collections')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const replaceItem = (item: Item) =>
    setData((d) => d && { ...d, items: d.items.map((i) => (i.id === item.id ? item : i)) })

  const allTags = [...new Set(data.items.flatMap((i) => i.tags))].sort()
  // Выбранный тег мог исчезнуть после редактирования.
  const activeTag = allTags.includes(tag) ? tag : ''
  const filtered = Boolean(type || activeTag)
  const shown = data.items.filter(
    (i) => (!type || i.type === type) && (!activeTag || i.tags.includes(activeTag)),
  )
  const targets = mine.filter((c) => c.slug !== slug)

  return (
    <div className="space-y-6">
      <header className="space-y-2 break-words">
        {data.cover && (
          <img src={data.cover} alt="" className="h-48 w-full rounded-xl object-cover" />
        )}
        <h1 className="text-3xl font-bold">{data.title}</h1>
        <p className="text-sm text-stone-500">
          <Link to={`/users/${data.owner.username}`} className="text-indigo-600">
            {data.owner.display_name}
          </Link>{' '}
          · {VISIBILITY[data.visibility]}
          {data.is_hidden && ' · скрыта модератором'}
        </p>
        <p className="whitespace-pre-line">{data.description}</p>
        <p className="flex flex-wrap gap-1">
          {data.tags.map((t) => (
            <span key={t} className="tag">
              #{t}
            </span>
          ))}
        </p>
        <div className="flex flex-wrap items-center gap-2">
          <LikeButton
            path={`/collections/${slug}/like`}
            liked={data.liked}
            count={data.likes_count}
            onChange={(like) => setData((d) => d && { ...d, ...like })}
          />
          {user && !data.is_owner && <ReportButton target={{ collection: slug }} />}
        </div>
        {user?.role === 'admin' && (
          <ModerationButtons
            path={`/admin/collections/${slug}`}
            hidden={data.is_hidden}
            name="подборку"
            onDone={(deleted) => (deleted ? navigate('/') : load())}
          />
        )}
        {data.is_owner && (
          <div className="flex gap-2">
            <button type="button" className="button-light" onClick={() => setEditing(!editing)}>
              {editing ? 'Отмена' : 'Редактировать'}
            </button>
            <button type="button" className="button-light text-red-600" onClick={remove}>
              Удалить подборку
            </button>
          </div>
        )}
      </header>

      {editing && (
        <CollectionForm
          collection={data}
          onSaved={(saved) => {
            setData(saved)
            setEditing(false)
          }}
        />
      )}
      {data.can_edit && <Collaborators slug={slug} isOwner={data.is_owner} onLeft={() => navigate('/collections')} />}
      {data.can_edit && (
        <AddItem
          slug={slug}
          onAdded={(item) => setData((d) => d && { ...d, items: [...d.items, item] })}
        />
      )}
      {error && <p className="text-red-600">{error}</p>}

      {data.items.length > 0 && (
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Тип"
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="input w-auto"
          >
            <option value="">Все типы</option>
            {Object.entries(ITEM_TYPES).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
          <select
            aria-label="Тег"
            value={activeTag}
            onChange={(e) => setTag(e.target.value)}
            className="input w-auto"
          >
            <option value="">Все теги</option>
            {allTags.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </div>
      )}

      {!shown.length && <p className="text-stone-500">Элементов нет.</p>}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((item, index) => (
          <li key={item.id}>
            <ItemCard
              item={item}
              canEdit={data.can_edit}
              onChange={replaceItem}
              saveTargets={data.is_owner ? undefined : targets}
            >
              {/* Порядок меняется только без фильтра, когда видны все соседи. */}
              {!filtered && (
                <>
                  <button
                    type="button"
                    aria-label="Переместить раньше"
                    className="button-light"
                    disabled={index === 0}
                    onClick={() => shift(index, -1)}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    aria-label="Переместить позже"
                    className="button-light"
                    disabled={index === shown.length - 1}
                    onClick={() => shift(index, 1)}
                  >
                    ↓
                  </button>
                </>
              )}
              {targets.length > 0 && (
                <select
                  aria-label="Перенести в подборку"
                  value=""
                  className="button-light max-w-full"
                  onChange={(e) => {
                    const collection = e.target.value
                    act(() => api(`/items/${item.id}/move`, 'POST', { collection }))
                  }}
                >
                  <option value="" disabled>
                    Перенести в…
                  </option>
                  {targets.map((c) => (
                    <option key={c.slug} value={c.slug}>
                      {c.title}
                    </option>
                  ))}
                </select>
              )}
              <button
                type="button"
                className="button-light text-red-600"
                onClick={() => {
                  if (window.confirm(`Удалить «${item.title}»?`)) {
                    act(() => api(`/items/${item.id}`, 'DELETE'))
                  }
                }}
              >
                Удалить
              </button>
            </ItemCard>
          </li>
        ))}
      </ul>
      <Comments slug={slug} />
    </div>
  )
}
