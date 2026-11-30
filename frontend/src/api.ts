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

export type Visibility = 'public' | 'link' | 'private'
export type ItemType = 'track' | 'movie' | 'image'

export const VISIBILITY: Record<Visibility, string> = {
  public: 'Публичная',
  link: 'По ссылке',
  private: 'Приватная',
}

export const ITEM_TYPES: Record<ItemType, string> = {
  track: 'Трек',
  movie: 'Фильм',
  image: 'Изображение',
}

export type Item = {
  id: number
  type: ItemType
  title: string
  creator: string
  cover_url: string | null
  source_url: string | null
  note: string
  tags: string[]
  likes_count: number
  liked: boolean
}

export type Collection = {
  slug: string
  title: string
  description: string
  cover: string | null
  visibility: Visibility
  is_hidden: boolean
  tags: string[]
  owner: Profile
  items_count: number
  likes_count: number
  comments_count: number
}

export type CollectionPage = Collection & {
  items: Item[]
  can_edit: boolean
  is_owner: boolean
  liked: boolean
}

export type CatalogResult = Pick<
  Item,
  'title' | 'creator' | 'cover_url' | 'source_url'
> & { external_id: string }

// «осень, кино» -> ['осень', 'кино']
export const parseTags = (text: string) => text.split(',').map((t) => t.trim()).filter(Boolean)

const MAX_BYTES = 10 * 1024 * 1024
export const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']

// Проверка файла на клиенте; сервер проверяет его ещё раз.
export function imageForm(file: File): FormData {
  if (!IMAGE_TYPES.includes(file.type) || file.size > MAX_BYTES) {
    throw new Error('Нужно изображение JPEG, PNG или WebP не больше 10 МБ')
  }
  const form = new FormData()
  form.append('file', file)
  return form
}

export type UserPage = Profile & {
  followers_count: number
  following_count: number
  is_following: boolean
}

export type Like = { liked: boolean; likes_count: number }

export type Comment = { id: number; text: string; created_at: string; author: Profile }

export type Notification = {
  id: number
  type: 'follow' | 'like' | 'comment' | 'invite'
  actor: Profile
  collection_slug: string | null
  collection_title: string | null
  is_read: boolean
  created_at: string
}

export type SearchResult = {
  collections: Collection[]
  users: Profile[]
  tags: { name: string; collections_count: number }[]
}

export const formatDate = (value: string) =>
  new Date(value).toLocaleString('ru-RU', { dateStyle: 'medium', timeStyle: 'short' })
