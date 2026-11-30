// Загрузка данных раздела с возможностью перечитать после действия.
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../api'

export function useLoad<T>(path: string) {
  const [result, setResult] = useState<{ path: string; data: T } | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(
    () =>
      api<T>(path)
        .then((data) => {
          setResult({ path, data })
          setError('')
        })
        .catch((e: Error) => setError(e.message)),
    [path],
  )

  useEffect(() => {
    load()
  }, [load])

  // Данные прошлого запроса не показываются под новым фильтром.
  const data = result?.path === path ? result.data : null
  return { data, error, load }
}
