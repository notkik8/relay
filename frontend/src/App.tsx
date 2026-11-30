import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Header from './components/Header'
import AuthPage from './pages/AuthPage'
import HomePage from './pages/HomePage'
import ProfilePage from './pages/ProfilePage'
import SettingsPage from './pages/SettingsPage'

export default function App() {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-8 text-center">Загрузка…</p>

  return (
    <>
      <Header />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route
            path="/login"
            element={user ? <Navigate to="/" /> : <AuthPage key="login" mode="login" />}
          />
          <Route
            path="/register"
            element={user ? <Navigate to="/" /> : <AuthPage key="register" mode="register" />}
          />
          <Route path="/users/:username" element={<ProfilePage />} />
          <Route path="/settings" element={user ? <SettingsPage /> : <Navigate to="/login" />} />
          <Route path="*" element={<p>Страница не найдена</p>} />
        </Routes>
      </main>
    </>
  )
}
