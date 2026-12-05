import { defineConfig, devices } from '@playwright/test'
import { randomBytes } from 'node:crypto'
import { fileURLToPath } from 'node:url'

const frontend = fileURLToPath(new URL('.', import.meta.url))
const root = fileURLToPath(new URL('..', import.meta.url))
function loopbackPort(name: string, fallback: number) {
  const value = process.env[name] ?? String(fallback)
  if (!/^\d+$/.test(value) || Number(value) < 1024 || Number(value) > 65535) {
    throw new Error(`${name} must be an unprivileged TCP port.`)
  }
  return Number(value)
}
const apiUrl = `http://127.0.0.1:${loopbackPort('BK_E2E_BACKEND_PORT',8001)}`
const frontendPort = loopbackPort('BK_E2E_FRONTEND_PORT',5174)
const frontendUrl = `http://127.0.0.1:${frontendPort}`
process.env.BK_E2E_DATABASE ??= 'test-p007-' + randomBytes(8).toString('hex')
export default defineConfig({
  testDir: './e2e',
  globalTeardown: './e2e/cleanup.ts',
  timeout: 60_000,
  expect: { timeout: 10_000 },
  workers: 1,
  reporter: 'list',
  use: {
    ...devices['Desktop Chrome'],
    baseURL: frontendUrl,
    channel: process.env.BK_PLAYWRIGHT_CHANNEL || 'msedge',
    ...(process.env.BK_VOICE_WAV ? { launchOptions:{ args:[
      '--use-fake-device-for-media-stream',
      `--use-file-for-fake-audio-capture=${process.env.BK_VOICE_WAV}`,
    ] } } : {}),
    trace: 'off',
  },
  webServer: [
    { command: '.venv\\Scripts\\python.exe scripts\\frontend_e2e_api.py', cwd: root,
      url: `${apiUrl}/ready`, timeout: 90_000, gracefulShutdown: { signal:'SIGINT', timeout:5000 } },
    { command: `npm run dev -- --port ${frontendPort} --strictPort`, cwd: frontend, url:`${frontendUrl}/login`, timeout:60_000,
      env: { VITE_BACKEND_URL:apiUrl } },
  ],
})
