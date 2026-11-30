import { Link } from 'react-router-dom'
import { useAuth } from '../auth'

export default function Header() {
  const { user, signOut } = useAuth()
  return (
    <header className="border-b border-stone-200 bg-white">
      <nav className="mx-auto flex max-w-5xl flex-wrap items-center gap-4 px-4 py-3">
        <Link to="/" className="mr-auto text-xl font-bold text-indigo-600">
          Relay
        </Link>
        {user ? (
          <>
            <Link to="/collections">Мои подборки</Link>
            <Link to={`/users/${user.username}`}>{user.display_name}</Link>
            <Link to="/settings">Настройки</Link>
            <button type="button" className="cursor-pointer" onClick={signOut}>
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
