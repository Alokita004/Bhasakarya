import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { ErrorBox, Heading, Loading } from './components/common/ui'
import { Shell } from './components/layout/Shell'
import { Approvals } from './pages/Approvals'
import { Business } from './pages/Business'
import { Inventory } from './pages/Inventory'
import { Knowledge } from './pages/Knowledge'
import { Live } from './pages/Live'
import { Login } from './pages/Login'
import { Overview } from './pages/Overview'
import { Settings } from './pages/Settings'
import { PreferencesProvider } from './providers/preferences'
import { SessionProvider, useSession } from './providers/session'
import { WorkspaceProvider } from './providers/workspace'

function Protected() {
  const { profile,loading,error,retry,logout } = useSession()
  const { pathname,search } = useLocation()
  if (loading) return <main className="route-state"><Loading text="Checking employee access…" /></main>
  if (error) return <main className="route-state"><ErrorBox error={error} retry={retry} />
    <button className="button button-secondary" onClick={() => void logout()}>Return to sign in</button></main>
  if (!profile) return <Navigate to="/login" state={{ from:pathname+search }} replace />
  if (!profile.plant_ids.length) return <main className="route-state"><ErrorBox error="Your employee profile has no assigned plant." />
    <button className="button button-secondary" onClick={() => void logout()}>Sign out</button></main>
  return <WorkspaceProvider key={profile.uid} profile={profile}><Shell /></WorkspaceProvider>
}

function LiveRoute() {
  const location = useLocation()
  return <Live key={location.state?.reset ? location.key : 'live'} />
}

function NotFound() {
  return <div className="page"><Heading title="Page not found" subtitle="This route is unavailable." />
    <Link to="/overview" className="button button-primary">Return to Overview</Link></div>
}

export function App() {
  return <PreferencesProvider><SessionProvider><BrowserRouter><Routes>
    <Route path="/login" element={<Login />} />
    <Route element={<Protected />}>
      <Route index element={<Navigate to="/overview" replace />} />
      <Route path="/overview" element={<Overview />} /><Route path="/live" element={<LiveRoute />} />
      <Route path="/inventory" element={<Inventory />} /><Route path="/work-orders" element={<Business key="orders" kind="work_order" />} />
      <Route path="/transfers" element={<Business key="transfers" kind="stock_transfer" />} />
      <Route path="/procurement" element={<Business key="procurement" kind="procurement" />} />
      <Route path="/knowledge" element={<Knowledge />} /><Route path="/approvals" element={<Approvals />} />
      <Route path="/settings" element={<Settings />} /><Route path="*" element={<NotFound />} />
    </Route>
  </Routes></BrowserRouter></SessionProvider></PreferencesProvider>
}
