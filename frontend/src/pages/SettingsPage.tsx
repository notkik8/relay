// Редактирование профиля: имя, описание, аватар.
import { useState, type ChangeEvent, type FormEvent } from 'react'
import { api, type Me } from '../api'
import { useAuth } from '../auth'
import Avatar from '../components/Avatar'

const MAX_BYTES = 10 * 1024 * 1024
const TYPES = ['image/jpeg', 'image/png', 'image/webp']

export default function SettingsPage() {
  const { user, setUser } = useAuth()
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function send(request: () => Promise<Me>, success: string) {
    setMessage('')
    setError('')
    try {
      setUser(await request())
      setMessage(success)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const body = Object.fromEntries(new FormData(event.currentTarget))
    send(() => api<Me>('/users/me', 'PATCH', body), 'Профиль сохранён')
  }

  function uploadAvatar(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    // Проверка на клиенте; сервер проверяет файл ещё раз.
    if (!TYPES.includes(file.type) || file.size > MAX_BYTES) {
      setMessage('')
      setError('Нужно изображение JPEG, PNG или WebP не больше 10 МБ')
      return
    }
    const form = new FormData()
    form.append('file', file)
    send(() => api<Me>('/users/me/avatar', 'PUT', form), 'Аватар обновлён')
  }

  return (
    <div className="mx-auto max-w-md space-y-6">
      <h1 className="text-2xl font-bold">Настройки профиля</h1>
      <div className="flex items-center gap-4">
        <Avatar user={user!} />
        <label className="block min-w-0">
          Новый аватар
          <input type="file" accept={TYPES.join()} onChange={uploadAvatar} className="input" />
        </label>
      </div>
      <form onSubmit={saveProfile} className="space-y-4">
        <label className="block">
          Отображаемое имя
          <input
            name="display_name"
            required
            maxLength={60}
            defaultValue={user!.display_name}
            className="input"
          />
        </label>
        <label className="block">
          О себе
          <textarea
            name="bio"
            rows={4}
            maxLength={500}
            defaultValue={user!.bio}
            className="input"
          />
        </label>
        <button className="button">Сохранить</button>
      </form>
      {message && <p className="text-green-700">{message}</p>}
      {error && <p className="text-red-600">{error}</p>}
    </div>
  )
}
