// Кнопки администратора: скрыть, вернуть или удалить подборку либо комментарий.
import { api, askReason } from '../api'

type Props = {
  path: string // например /admin/comments/5
  hidden: boolean
  name: string // «подборку» или «комментарий»
  onDone: (deleted: boolean) => void
}

export default function ModerationButtons({ path, hidden, name, onDone }: Props) {
  async function run(request: () => Promise<unknown>, deleted = false) {
    try {
      await request()
      onDone(deleted)
    } catch (e) {
      window.alert((e as Error).message)
    }
  }

  function hide() {
    if (hidden) return run(() => api(`${path}/hide`, 'DELETE'))
    const body = askReason(`Почему скрыть ${name}?`)
    if (body) run(() => api(`${path}/hide`, 'POST', body))
  }

  function remove() {
    const body = askReason(`Причина удаления. Удалить ${name} без возможности восстановления?`)
    if (body) run(() => api(`${path}/delete`, 'POST', body), true)
  }

  return (
    <div className="flex flex-wrap gap-2">
      <button type="button" className="button-light" onClick={hide}>
        {hidden ? 'Вернуть' : 'Скрыть'} {name}
      </button>
      <button type="button" className="button-light text-red-600" onClick={remove}>
        Удалить {name} (модератор)
      </button>
    </div>
  )
}
