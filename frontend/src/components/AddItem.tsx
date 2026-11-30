// Добавление трека, фильма или изображения в подборку.
import { useState, type FormEvent } from 'react'
import {
  api,
  IMAGE_TYPES,
  imageForm,
  ITEM_TYPES,
  type CatalogResult,
  type Item,
  type ItemType,
} from '../api'

type Props = { slug: string; onAdded: (item: Item) => void }

export default function AddItem({ slug, onAdded }: Props) {
  const [type, setType] = useState<ItemType>('track')
  return (
    <section className="space-y-3 rounded-xl border border-stone-200 bg-white p-4">
      <div className="flex flex-wrap gap-2">
        {(Object.keys(ITEM_TYPES) as ItemType[]).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={type === value}
            className={type === value ? 'button' : 'button-light'}
            onClick={() => setType(value)}
          >
            {ITEM_TYPES[value]}
          </button>
        ))}
      </div>
      {type === 'image' ? (
        <AddImage slug={slug} onAdded={onAdded} />
      ) : (
        <CatalogSearch key={type} type={type} slug={slug} onAdded={onAdded} />
      )}
    </section>
  )
}

function CatalogSearch({ type, slug, onAdded }: Props & { type: ItemType }) {
  const [results, setResults] = useState<CatalogResult[] | null>(null)
  const [message, setMessage] = useState('')

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = new FormData(event.currentTarget).get('q') as string
    setMessage('Поиск…')
    setResults(null)
    try {
      const found = await api<CatalogResult[]>(`/catalog/${type}?q=${encodeURIComponent(query)}`)
      setResults(found)
      setMessage(found.length ? '' : 'Ничего не найдено')
    } catch (e) {
      setMessage((e as Error).message)
    }
  }

  async function add(result: CatalogResult) {
    setMessage('')
    try {
      const body = { type, external_id: result.external_id }
      onAdded(await api<Item>(`/collections/${slug}/items`, 'POST', body))
      setMessage(`Добавлено: ${result.title}`)
    } catch (e) {
      setMessage((e as Error).message)
    }
  }

  return (
    <>
      <form onSubmit={search} className="flex gap-2">
        <input
          name="q"
          required
          maxLength={100}
          aria-label="Поиск в каталоге"
          placeholder={type === 'track' ? 'Название или исполнитель' : 'Название фильма'}
          className="input"
        />
        <button className="button">Найти</button>
      </form>
      {message && <p role="status">{message}</p>}
      <ul className="max-h-80 space-y-2 overflow-y-auto">
        {results?.map((r) => (
          <li key={r.external_id} className="flex items-center gap-3">
            {r.cover_url && <img src={r.cover_url} alt="" className="size-12 object-cover" />}
            <div className="mr-auto min-w-0 break-words">
              <p>{r.title}</p>
              <p className="text-sm text-stone-500">{r.creator}</p>
            </div>
            <button type="button" className="button-light" onClick={() => add(r)}>
              Добавить
            </button>
          </li>
        ))}
      </ul>
    </>
  )
}

// Браузер сам проверяет, что по ссылке действительно картинка.
function loadImage(url: string) {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = resolve
    image.onerror = () => reject(new Error('По этой ссылке нет изображения'))
    image.src = url
  })
}

function AddImage({ slug, onAdded }: Props) {
  const [message, setMessage] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const element = event.currentTarget
    const form = new FormData(element)
    const title = form.get('title') as string
    const url = form.get('url') as string
    const file = form.get('file') as File
    setMessage('Загрузка…')
    try {
      let item: Item
      if (file.size) {
        const upload = imageForm(file)
        upload.append('title', title)
        item = await api<Item>(`/collections/${slug}/images`, 'POST', upload)
      } else if (url) {
        await loadImage(url)
        item = await api<Item>(`/collections/${slug}/items`, 'POST', { type: 'image', url, title })
      } else {
        throw new Error('Выберите файл или укажите ссылку')
      }
      onAdded(item)
      element.reset()
      setMessage('Добавлено')
    } catch (e) {
      setMessage((e as Error).message)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <label className="block">
        Подпись
        <input name="title" required maxLength={100} className="input" />
      </label>
      <label className="block">
        Файл с устройства
        <input name="file" type="file" accept={IMAGE_TYPES.join()} className="input" />
      </label>
      <label className="block">
        или ссылка на изображение
        <input name="url" type="url" placeholder="https://" className="input" />
      </label>
      <button className="button">Добавить</button>
      {message && <p role="status">{message}</p>}
    </form>
  )
}
