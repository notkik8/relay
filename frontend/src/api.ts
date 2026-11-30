// Обращения к серверу.

export type Profile = {
  id: number
  username: string
  display_name: string
  bio: string
  avatar: string | null
}

export type Me = Profile & { email: string; role: 'user' | 'admin' }

const TOKEN_KEY = 'relay_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// body: обычный объект уходит как JSON, FormData (файлы) без изменений.
export async function api<T>(path: string, method = 'GET', body?: object): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const isForm = body instanceof FormData
  if (body && !isForm) headers['Content-Type'] = 'application/json'

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: isForm ? body : body && JSON.stringify(body),
  }).catch(() => {
    throw new ApiError(0, 'Нет связи с сервером')
  })

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    // FastAPI возвращает строку, а при ошибке проверки полей список.
    const message =
      typeof data?.detail === 'string' ? data.detail : 'Проверьте правильность заполнения полей'
    throw new ApiError(response.status, message)
  }
  return data as T
}
