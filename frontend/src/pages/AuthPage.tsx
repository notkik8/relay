// Вход и регистрация: одна форма с двумя режимами.
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth'

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { signIn } = useAuth()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const isRegister = mode === 'register'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const body = Object.fromEntries(new FormData(event.currentTarget))
    try {
      await signIn(`/auth/${mode}`, body)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto max-w-sm space-y-4">
      <h1 className="text-2xl font-bold">{isRegister ? 'Регистрация' : 'Вход'}</h1>
      {isRegister ? (
        <>
          <label className="block">
            Электронная почта
            <input name="email" type="email" required autoComplete="email" className="input" />
          </label>
          <label className="block">
            Имя пользователя
            <input
              name="username"
              required
              pattern="[a-zA-Z0-9_]{3,30}"
              title="3–30 латинских букв, цифр или знаков _"
              autoComplete="username"
              className="input"
            />
          </label>
        </>
      ) : (
        <label className="block">
          Почта или имя пользователя
          <input name="login" required autoComplete="username" className="input" />
        </label>
      )}
      <label className="block">
        Пароль
        <input
          name="password"
          type="password"
          required
          minLength={isRegister ? 8 : undefined}
          maxLength={128}
          autoComplete={isRegister ? 'new-password' : 'current-password'}
          className="input"
        />
      </label>
      {error && <p className="text-red-600">{error}</p>}
      <button className="button w-full" disabled={busy}>
        {isRegister ? 'Зарегистрироваться' : 'Войти'}
      </button>
      <p className="text-center text-sm">
        <Link to={isRegister ? '/login' : '/register'} className="text-indigo-600">
          {isRegister ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться'}
        </Link>
      </p>
    </form>
  )
}
