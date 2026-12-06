import { Activity, Boxes, ClipboardList, Menu, Mic2, Plus, Settings, ShieldCheck, ShoppingCart, Sparkles, Warehouse, BookOpen, LayoutDashboard, X } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { usePreferences } from '../../providers/preferences'
import { useWorkspace } from '../../providers/workspace'
import { Badge, Button, label, plantLabel } from '../common/ui'

const routes = [
  ['/overview', 'Overview', LayoutDashboard], ['/live', 'Bhasha Live', Mic2], ['/knowledge', 'Knowledge Base', BookOpen],
  ['/inventory', 'Inventory', Boxes], ['/work-orders', 'Work Orders', ClipboardList], ['/transfers', 'Stock Transfers', Warehouse],
  ['/procurement', 'Procurement', ShoppingCart], ['/approvals', 'Supervisor Approvals', ShieldCheck], ['/settings', 'Settings', Settings],
] as const

export function Brand({ compact = false }: { compact?: boolean }) {
  return <div className="brand"><span className="brand-icon"><Sparkles size={compact ? 17 : 21} /></span>
    <span><strong>BhashaKarya</strong>{!compact && <small>ENTERPRISE OPERATIONS</small>}</span>
  </div>
}

export function ThemeSwitch() {
  const { theme, setTheme } = usePreferences()
  return <div className="segmented" aria-label="Theme">
    {(['light', 'dark'] as const).map(value => <button key={value} aria-pressed={theme === value} onClick={() => setTheme(value)}>{label(value)}</button>)}
  </div>
}

export function Shell() {
  const { profile, plant, setPlant } = useWorkspace()
  const preferences = usePreferences()
  const [menuKey, setMenuKey] = useState<string | null>(null)
  const location = useLocation()
  const open = menuKey === location.key
  const activePage = routes.find(([path]) => path === location.pathname)?.[1]
  const initials = profile.display_name.split(' ').filter(Boolean).slice(0, 2).map(word => word[0]).join('')
  return <div className="workspace">
    <a href="#main" className="skip">Skip to content</a>
    {open && <button className="nav-scrim" onClick={() => setMenuKey(null)} aria-label="Close navigation" />}
    <aside className={`sidebar ${open ? 'is-open' : ''}`} aria-label="Workspace sidebar">
      <div className="sidebar-top"><Brand /><Button className="mobile-menu" variant="ghost" onClick={() => setMenuKey(null)} aria-label="Close navigation"><X size={20} /></Button></div>
      <Link className="button button-gradient new-conversation" to="/live" state={{ reset: true }} onClick={() => setMenuKey(null)}><Plus size={18} /> New conversation</Link>
      <nav aria-label="Main navigation">
        {routes.filter(([path]) => path !== '/approvals' || profile.role === 'supervisor').map(([path, title, Icon]) =>
          <NavLink key={path} to={path} title={title} onClick={() => setMenuKey(null)}><Icon size={18} /> <span>{title}</span></NavLink>)}
      </nav>
      <div className="sidebar-footer">
        <div className="theme-line"><span>Theme</span><ThemeSwitch /></div>
        <Link to="/settings" className="profile-tile"><span className="avatar">{initials}</span>
          <div><strong>{profile.display_name}</strong><small>{label(profile.role)} · {plantLabel(plant)}</small></div>
        </Link>
      </div>
    </aside>
    <div className="workspace-body">
      <header className="topbar">
        <div className="topbar-title"><Button className="mobile-menu" variant="ghost" onClick={() => setMenuKey(location.key)} aria-label="Open navigation" aria-expanded={open}><Menu size={20} /></Button>
          <span className="topbar-sign"><Activity size={16} /> Operations workspace</span><span className="crumb">{activePage}</span>
        </div>
        <div className="topbar-controls">
          {location.pathname === '/live' && <select className="language" aria-label="Preferred language" value={preferences.language} onChange={event => preferences.setLanguage(event.target.value as typeof preferences.language)}>
            <option>English</option><option>हिंदी</option><option>Hinglish</option>
          </select>}
          <select aria-label="Plant" value={plant} onChange={event => setPlant(event.target.value)}>
            {profile.plant_ids.map(id => <option key={id} value={id}>{plantLabel(id)}</option>)}
          </select>
          <Badge>{profile.mode === 'cloud' ? 'Cloud Demo' : 'Local Demo'}</Badge>
          <Link className="top-avatar avatar" to="/settings" aria-label="Employee settings">{initials}</Link>
        </div>
      </header>
      <main id="main" tabIndex={-1} key={plant}><Outlet /></main>
    </div>
  </div>
}
