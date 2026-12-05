const env = import.meta.env

function loopback(value: string, port?: string) {
  const url = new URL(value)
  if (url.protocol !== 'http:' || !['127.0.0.1', 'localhost'].includes(url.hostname) ||
      !url.port || (port && url.port !== port) || url.username || url.password || url.search || url.hash || url.pathname !== '/') {
    throw new Error('Configure the local loopback service URLs before starting BhashaKarya.')
  }
  return url.origin
}

const mode = env.VITE_APP_MODE || 'local'
const projectId = env.VITE_FIREBASE_PROJECT_ID || 'demo-bhashakarya'
if (mode !== 'local' || projectId !== 'demo-bhashakarya') {
  throw new Error('This build requires the demo Firebase project and the local backend.')
}

export const config = {
  mode,
  projectId,
  backend: loopback(env.VITE_BACKEND_URL || 'http://127.0.0.1:8000'),
  authEmulator: loopback(env.VITE_FIREBASE_AUTH_EMULATOR_URL || 'http://127.0.0.1:9099', '9099'),
}
