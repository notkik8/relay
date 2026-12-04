// Форма подборки: используется и при создании, и при редактировании.
import { useState, type FormEvent } from 'react'
import {
  api,
  IMAGE_TYPES,
  imageForm,
  parseTags,
  VISIBILITY,
  type CollectionPage,
} from '../api'

type Props = {
  collection?: CollectionPage
  onSaved: (saved: CollectionPage) => void
}

export default function CollectionForm({ collection, onSaved }: Props) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const form = new FormData(event.currentTarget)
    const cover = form.get('cover') as File
    const body = {
      title: form.get('title'),
      description: form.get('description'),
      visibility: form.get('visibility'),
      tags: parseTags(form.get('tags') as string),
    }
    try {
      // Файл проверяется до сохранения, чтобы не создать подборку наполовину.
      const coverForm = cover.size ? imageForm(cover) : null
      let saved = collection
        ? await api<CollectionPage>(`/collections/${collection.slug}`, 'PATCH', body)
        : await api<CollectionPage>('/collections', 'POST', body)
      if (coverForm) {
        saved = await api<CollectionPage>(`/collections/${saved.slug}/cover`, 'PUT', coverForm)
      }
      onSaved(saved)
    } catch (e) {
      setError((e as Error).message)
    }
    setBusy(false)
  }

  return (
    <form onSubmit={submit} className="space-y-3 rounded-xl border border-stone-200 bg-white p-4">
      <label className="block">
        Название
        <input
          name="title"
          required
          maxLength={100}
          defaultValue={collection?.title}
          className="input"
        />
      </label>
      <label className="block">
        Описание
        <textarea
          name="description"
          maxLength={1000}
          defaultValue={collection?.description}
          className="input"
        />
      </label>
      <label className="block">
        Видимость
        <select
          name="visibility"
          defaultValue={collection?.visibility ?? 'private'}
          className="input"
        >
          {Object.entries(VISIBILITY).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label className="block">
        Теги через запятую
        <input name="tags" defaultValue={collection?.tags.join(', ')} className="input" />
      </label>
      <label className="block">
        Обложка
        <input name="cover" type="file" accept={IMAGE_TYPES.join()} className="input" />
      </label>
      {error && <p className="text-red-600">{error}</p>}
      <button className="button" disabled={busy}>
        {collection ? 'Сохранить' : 'Создать'}
      </button>
    </form>
  )
}
