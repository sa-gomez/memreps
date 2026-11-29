import { useQuery } from '@tanstack/react-query'
import { NavLink, Outlet } from 'react-router'
import { api, unwrap } from '../api/client'
import { useAuth } from '../auth'

export function Layout() {
  const { signOut } = useAuth()
  const stats = useQuery({
    queryKey: ['stats'],
    queryFn: async () => unwrap(await api.GET('/stats')),
  })
  const due = stats.data?.due_now ?? 0

  return (
    <div className="shell">
      <header className="topbar">
        <span className="brand">memreps</span>
        <nav>
          <NavLink to="/" end>
            Review{due > 0 && <span className="badge">{due}</span>}
          </NavLink>
          <NavLink to="/items">Items</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
        <button type="button" className="link" onClick={() => void signOut()}>
          Sign out
        </button>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  )
}
