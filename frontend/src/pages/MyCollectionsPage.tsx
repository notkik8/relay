import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type Collection } from '../api'
import CollectionForm from '../components/CollectionForm'
import CollectionGrid from '../components/CollectionGrid'

export default function MyCollectionsPage() {
  const [collections, setCollections] = useState<Collection[] | null>(null)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    api<Collection[]>('/collections/mine')
      .then(setCollections)
      .catch((e: Error) => setError(e.message))
  }, [])

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">Мои подборки</h1>
        <button type="button" className="button" onClick={() => setCreating(!creating)}>
          {creating ? 'Отмена' : 'Новая подборка'}
        </button>
      </div>
      {creating && <CollectionForm onSaved={(saved) => navigate(`/c/${saved.slug}`)} />}
      {error && <p className="text-red-600">{error}</p>}
      {collections && <CollectionGrid collections={collections} empty="Подборок пока нет." />}
    </div>
  )
}
