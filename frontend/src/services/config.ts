const env = import.meta.env

function loopback(value: string, port?: string) {
  const url = new URL(value)
  if (url.protocol !== 'http:' || !['127.0.0.1', 'localhost'].includes(url.hostname) ||
      !url.port || (port && url.port !== port) || url.username || url.password || url.search || url.hash || url.pathname !== '/') {
    throw new Error('Configure the local loopback service URLs before starting BhashaKarya.')
  }
  return url.origin
}

function loadConfig() {
  if (import.meta.env.MODE !== 'cloud') {
    const projectId = env.VITE_FIREBASE_PROJECT_ID || 'demo-bhashakarya'
    if (projectId !== 'demo-bhashakarya' || (env.VITE_APP_MODE && env.VITE_APP_MODE !== 'local')) {
      throw new Error('Local mode requires the emulator project.')
    }
    return {
      mode: 'local',
      backend: loopback(env.VITE_BACKEND_URL || 'http://127.0.0.1:8000'),
      authEmulator: loopback(env.VITE_FIREBASE_AUTH_EMULATOR_URL || 'http://127.0.0.1:9099', '9099'),
      firebase: { projectId, apiKey: 'demo-emulator-key' },
    } as const
  }

  const projectId = env.VITE_FIREBASE_PROJECT_ID
  const apiKey = env.VITE_FIREBASE_API_KEY
  const authDomain = env.VITE_FIREBASE_AUTH_DOMAIN
  const appId = env.VITE_FIREBASE_APP_ID
  if (env.VITE_APP_MODE !== 'cloud' || projectId !== 'bhashakarya-hackathon' ||
      authDomain !== 'bhashakarya-hackathon.firebaseapp.com' ||
      appId !== '1:13979720422:web:00eadf9767bbb4f442b927' || !apiKey?.startsWith('AIza') ||
      env.VITE_FIREBASE_AUTH_EMULATOR_URL) {
    throw new Error('Configure the registered Firebase web app for cloud mode.')
  }
  const backend = new URL(env.VITE_BACKEND_URL)
  if (backend.protocol !== 'https:' || backend.username || backend.password || backend.search ||
      backend.hash || backend.pathname !== '/' || ['localhost', '127.0.0.1', '[::1]'].includes(backend.hostname)) {
    throw new Error('Cloud mode requires a non-loopback HTTPS backend origin.')
  }
  return { mode: 'cloud', backend: backend.origin, firebase: { projectId, apiKey, authDomain, appId } } as const
}

export const config = loadConfig()
