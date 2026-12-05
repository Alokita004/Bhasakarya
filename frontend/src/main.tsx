import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource-variable/jetbrains-mono'
import './styles/app.css'

const root = createRoot(document.getElementById('root')!)
import('./App').then(({ App }) => {
  root.render(<StrictMode><App /></StrictMode>)
}).catch(() => root.render(<main className="route-state"><div className="error-box" role="alert">
  BhashaKarya could not start. Verify the local frontend service configuration and reload.
</div></main>))
