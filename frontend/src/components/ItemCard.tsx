// Карточка элемента: трек, фильм или изображение.
import { useState, type FormEvent, type ReactNode } from 'react'
import { api, ITEM_TYPES, parseTags, type Item } from '../api'

type Props = {
  item: Item
  canEdit: boolean
  onChange: (item: Item) => void
  children?: ReactNode // кнопки порядка, переноса и удаления
}

export default function ItemCard({ item, canEdit, onChange, children }: Props) {
  const [editing, setEditing] = useState(false)
  const [audio, setAudio] = useState('')
  const [error, setError] = useState('')

  async function play() {
    setError('')
    try {
      setAudio((await api<{ url: string }>(`/items/${item.id}/preview`)).url)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const body = { note: form.get('note'), tags: parseTags(form.get('tags') as string) }
    try {
      onChange(await api<Item>(`/items/${item.id}`, 'PATCH', body))
      setEditing(false)
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const shape = item.type === 'movie' ? 'aspect-2/3' : 'aspect-square'

  return (
    <article className="flex h-full flex-col overflow-hidden rounded-xl border border-stone-200 bg-white">
      {item.cover_url && (
        <img src={item.cover_url} alt="" loading="lazy" className={`${shape} w-full object-cover`} />
      )}
      <div className="flex flex-1 flex-col gap-2 p-3 break-words">
        <p className="text-xs text-stone-500 uppercase">{ITEM_TYPES[item.type]}</p>
        <h3 className="font-semibold">{item.title}</h3>
        {item.creator && <p className="text-sm text-stone-600">{item.creator}</p>}
        {item.source_url && (
          <a
            href={item.source_url}
            target="_blank"
            rel="noreferrer"
            className="text-sm text-indigo-600"
          >
            Источник
          </a>
        )}
        {item.type === 'track' &&
          (audio ? (
            <audio src={audio} controls autoPlay className="w-full" />
          ) : (
            <button type="button" className="button-light" onClick={play}>
              ▶ Прослушать фрагмент
            </button>
          ))}
        {item.tags.length > 0 && (
          <p className="flex flex-wrap gap-1">
            {item.tags.map((t) => (
              <span key={t} className="tag">
                #{t}
              </span>
            ))}
          </p>
        )}
        {editing ? (
          <form onSubmit={save} className="space-y-2">
            <textarea
              name="note"
              aria-label="Заметка"
              placeholder="Заметка"
              maxLength={1000}
              defaultValue={item.note}
              className="input"
            />
            <input
              name="tags"
              aria-label="Теги через запятую"
              placeholder="Теги через запятую"
              defaultValue={item.tags.join(', ')}
              className="input"
            />
            <button className="button">Сохранить</button>
          </form>
        ) : (
          item.note && <p className="text-sm whitespace-pre-line italic">{item.note}</p>
        )}
        {error && <p className="text-sm text-red-600">{error}</p>}
        {canEdit && (
          <div className="mt-auto flex flex-wrap gap-2 pt-2">
            <button type="button" className="button-light" onClick={() => setEditing(!editing)}>
              {editing ? 'Отмена' : 'Заметка и теги'}
            </button>
            {children}
          </div>
        )}
      </div>
    </article>
  )
}
