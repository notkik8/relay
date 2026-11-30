// Адаптивная сетка карточек подборок.
import { Link } from 'react-router-dom'
import { VISIBILITY, type Collection } from '../api'

export default function CollectionGrid(props: { collections: Collection[]; empty: string }) {
  if (!props.collections.length) return <p className="text-stone-500">{props.empty}</p>
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {props.collections.map((c) => (
        <li key={c.slug}>
          <Link
            to={`/c/${c.slug}`}
            className="block h-full overflow-hidden rounded-xl border border-stone-200 bg-white hover:shadow-md"
          >
            {c.cover ? (
              <img src={c.cover} alt="" className="aspect-video w-full object-cover" />
            ) : (
              <div className="aspect-video bg-indigo-100" />
            )}
            <div className="p-3 break-words">
              <h2 className="font-semibold">{c.title}</h2>
              <p className="text-sm text-stone-500">
                {c.owner.display_name} · элементов: {c.items_count} · {VISIBILITY[c.visibility]}
              </p>
              <p className="text-sm text-stone-500">
                ♥ {c.likes_count} · комментариев: {c.comments_count}
              </p>
            </div>
          </Link>
        </li>
      ))}
    </ul>
  )
}
