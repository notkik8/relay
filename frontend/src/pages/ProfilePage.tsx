import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api, type Collection, type UserPage } from '../api'
import { useAuth } from '../auth'
import Avatar from '../components/Avatar'
import CollectionGrid from '../components/CollectionGrid'

export default function ProfilePage() {
  const { username } = useParams()
  // Адрес другого профиля создаёт компонент заново, поэтому старые данные не мелькают.
  return <ProfileCard key={username} username={username!} />
}

function ProfileCard({ username }: { username: string }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [profile, setProfile] = useState<UserPage | null>(null)
  const [collections, setCollections] = useState<Collection[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api<UserPage>(`/users/${encodeURIComponent(username)}`)
      .then(setProfile)
      .catch((e: Error) => setError(e.message))
    api<Collection[]>(`/users/${encodeURIComponent(username)}/collections`)
      .then(setCollections)
      .catch(() => {}) // об ошибке сообщит запрос профиля
  }, [username])

  async function toggleFollow() {
    if (!user) return navigate('/login')
    const following = !profile!.is_following
    try {
      await api(`/users/${profile!.username}/follow`, following ? 'PUT' : 'DELETE')
      setProfile(await api<UserPage>(`/users/${profile!.username}`))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  if (error) return <p className="text-red-600">{error}</p>
  if (!profile) return <p>Загрузка…</p>

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-4">
      <Avatar user={profile} />
      <div className="min-w-0 break-words">
        <h1 className="text-2xl font-bold">{profile.display_name}</h1>
        <p className="text-stone-500">@{profile.username}</p>
        <p className="text-sm">
          Подписчиков: {profile.followers_count} · Подписок: {profile.following_count}
        </p>
        <p className="mt-2 whitespace-pre-line">{profile.bio}</p>
        {user?.id !== profile.id && (
          <button type="button" className="button mt-3" onClick={toggleFollow}>
            {profile.is_following ? 'Отписаться' : 'Подписаться'}
          </button>
        )}
      </div>
      </div>
      <CollectionGrid collections={collections} empty="Публичных подборок пока нет." />
    </div>
  )
}
