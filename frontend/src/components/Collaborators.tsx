// Соавторы подборки: владелец приглашает и убирает, соавтор может выйти сам.
import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, type Profile } from '../api'
import { useAuth } from '../auth'

type Props = { slug: string; isOwner: boolean; onLeft: () => void }

export default function Collaborators({ slug, isOwner, onLeft }: Props) {
  const { user } = useAuth()
  const [people, setPeople] = useState<Profile[]>([])
  const [error, setError] = useState('')
  const url = `/collections/${slug}/collaborators`

  useEffect(() => {
    api<Profile[]>(url)
      .then(setPeople)
      .catch((e: Error) => setError(e.message))
  }, [url])

  async function invite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    setError('')
    try {
      await api(url, 'POST', Object.fromEntries(new FormData(form)))
      setPeople(await api<Profile[]>(url))
      form.reset()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  async function remove(person: Profile) {
    setError('')
    try {
      await api(`${url}/${person.username}`, 'DELETE')
      if (person.id === user!.id) onLeft()
      else setPeople((list) => list.filter((p) => p.id !== person.id))
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <section className="space-y-2 rounded-xl border border-stone-200 bg-white p-4">
      <h2 className="font-semibold">Соавторы</h2>
      {!people.length && <p className="text-sm text-stone-500">Соавторов пока нет.</p>}
      <ul className="flex flex-wrap gap-2">
        {people.map((p) => (
          <li key={p.id} className="flex items-center gap-2">
            <Link to={`/users/${p.username}`} className="text-indigo-600">
              {p.display_name}
            </Link>
            {(isOwner || p.id === user!.id) && (
              <button type="button" className="button-light" onClick={() => remove(p)}>
                {isOwner ? 'Убрать' : 'Выйти'}
              </button>
            )}
          </li>
        ))}
      </ul>
      {isOwner && (
        <form onSubmit={invite} className="flex flex-wrap gap-2">
          <input
            name="username"
            required
            maxLength={30}
            aria-label="Имя пользователя соавтора"
            placeholder="Имя пользователя"
            className="input max-w-xs"
          />
          <button className="button">Пригласить</button>
        </form>
      )}
      {error && <p className="text-red-600">{error}</p>}
    </section>
  )
}
