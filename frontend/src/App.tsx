import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Header from './components/Header'
import AdminPage from './pages/AdminPage'
import AuthPage from './pages/AuthPage'
import CollectionPage from './pages/CollectionPage'
import HomePage from './pages/HomePage'
import MyCollectionsPage from './pages/MyCollectionsPage'
import NotificationsPage from './pages/NotificationsPage'
import ProfilePage from './pages/ProfilePage'
import SearchPage from './pages/SearchPage'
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
          <Route
            path="/admin"
            element={user?.role === 'admin' ? <AdminPage /> : <Navigate to="/" />}
          />
          <Route path="/search" element={<SearchPage />} />
          <Route
            path="/notifications"
            element={user ? <NotificationsPage /> : <Navigate to="/login" />}
          />
          <Route path="/c/:slug" element={<CollectionPage />} />
          <Route
            path="/collections"
            element={user ? <MyCollectionsPage /> : <Navigate to="/login" />}
          />
          <Route path="/users/:username" element={<ProfilePage />} />
          <Route path="/settings" element={user ? <SettingsPage /> : <Navigate to="/login" />} />
          <Route path="*" element={<p>Страница не найдена</p>} />
        </Routes>
      </main>
    </>
  )
}
