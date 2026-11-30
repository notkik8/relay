import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, type Collection, type Profile } from '../api'
import Avatar from '../components/Avatar'
import CollectionGrid from '../components/CollectionGrid'

export default function ProfilePage() {
  const { username } = useParams()
  // Адрес другого профиля создаёт компонент заново, поэтому старые данные не мелькают.
  return <ProfileCard key={username} username={username!} />
}

function ProfileCard({ username }: { username: string }) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [collections, setCollections] = useState<Collection[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api<Profile>(`/users/${encodeURIComponent(username)}`)
      .then(setProfile)
      .catch((e: Error) => setError(e.message))
    api<Collection[]>(`/users/${encodeURIComponent(username)}/collections`)
      .then(setCollections)
      .catch(() => {}) // об ошибке сообщит запрос профиля
  }, [username])

  if (error) return <p className="text-red-600">{error}</p>
  if (!profile) return <p>Загрузка…</p>

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-4">
      <Avatar user={profile} />
      <div className="min-w-0 break-words">
        <h1 className="text-2xl font-bold">{profile.display_name}</h1>
        <p className="text-stone-500">@{profile.username}</p>
        <p className="mt-2 whitespace-pre-line">{profile.bio}</p>
      </div>
      </div>
      <CollectionGrid collections={collections} empty="Публичных подборок пока нет." />
    </div>
  )
}
