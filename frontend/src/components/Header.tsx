// Верхняя панель: поиск и навигация.
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'

export default function Header() {
  const { user, signOut } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [unread, setUnread] = useState(0)

  // Счётчик обновляется при переходах между страницами.
  useEffect(() => {
    if (!user) return
    api<{ count: number }>('/notifications/unread')
      .then((r) => setUnread(r.count))
      .catch(() => {})
  }, [user, pathname])

  useEffect(() => {
    const reset = () => setUnread(0)
    window.addEventListener('notifications-read', reset)
    return () => window.removeEventListener('notifications-read', reset)
  }, [])

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = new FormData(event.currentTarget).get('q') as string
    navigate(`/search?q=${encodeURIComponent(query.trim())}`)
  }

  return (
    <header className="border-b border-stone-200 bg-white">
      <nav className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <Link to="/" className="text-xl font-bold text-indigo-600">
          Relay
        </Link>
        <form onSubmit={search} role="search" className="min-w-40 flex-1">
          <input
            name="q"
            type="search"
            required
            maxLength={100}
            aria-label="Поиск подборок, пользователей и тегов"
            placeholder="Поиск"
            className="input py-1"
          />
        </form>
        {user ? (
          <>
            <Link to="/collections">Мои подборки</Link>
            <Link to="/notifications">Уведомления{unread > 0 && ` (${unread})`}</Link>
            <Link to={`/users/${user.username}`}>{user.display_name}</Link>
            <Link to="/settings">Настройки</Link>
            {user.role === 'admin' && <Link to="/admin">Админ-панель</Link>}
            <button
              type="button"
              className="cursor-pointer"
              onClick={() => {
                signOut()
                navigate('/')
              }}
            >
              Выйти
            </button>
          </>
        ) : (
          <>
            <Link to="/login">Войти</Link>
            <Link to="/register" className="button">
              Регистрация
            </Link>
          </>
        )}
      </nav>
    </header>
  )
}
