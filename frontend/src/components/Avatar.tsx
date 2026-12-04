import type { Profile } from '../api'

export default function Avatar({ user }: { user: Profile }) {
  const box = 'size-20 shrink-0 rounded-full'
  if (user.avatar) return <img src={user.avatar} alt="" className={`${box} object-cover`} />
  return (
    <div className={`${box} grid place-items-center bg-indigo-100 text-2xl text-indigo-700`}>
      {user.display_name.charAt(0).toUpperCase()}
    </div>
  )
}
