import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './hosted-e2e',
  workers: 1,
  timeout: 90000,
  reporter: 'list',
  use: {
    ...devices['Desktop Chrome'],
    channel: 'msedge',
    baseURL: 'https://bhashakarya-hackathon.web.app',
    launchOptions: { args: ['--use-fake-device-for-media-stream'] },
    permissions: ['microphone'],
    trace: 'off',
    screenshot: 'off',
  },
})
