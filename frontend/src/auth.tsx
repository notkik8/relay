// Кто сейчас вошёл в систему. Доступно любой странице через useAuth().
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, ApiError, getToken, setToken, type Me } from './api'

type Auth = {
  user: Me | null
  loading: boolean
  signIn: (path: '/auth/login' | '/auth/register', body: object) => Promise<void>
  signOut: () => void
  setUser: (user: Me) => void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null)
  const [loading, setLoading] = useState(() => getToken() !== null)

  useEffect(() => {
    if (!getToken()) return
    api<Me>('/users/me')
      .then(setUser)
      .catch((error) => {
        if (error instanceof ApiError && error.status === 401) setToken(null)
      })
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    const expired = () => setUser(null)
    window.addEventListener('session-expired', expired)
    return () => window.removeEventListener('session-expired', expired)
  }, [])

  async function signIn(path: string, body: object) {
    setToken(null)
    const result = await api<{ token: string; user: Me }>(path, 'POST', body)
    setToken(result.token)
    setUser(result.user)
  }

  function signOut() {
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, signIn, signOut, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)!
}
