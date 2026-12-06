import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

type Role = 'technician' | 'supervisor' | 'administrator'

const roles = {
  technician: 'emp-001@bhashakarya.example',
  supervisor: 'emp-004@bhashakarya.example',
  administrator: 'emp-005@bhashakarya.example',
}

async function login(page: Page, role: Role) {
  const password = process.env['BK_HOSTING_' + role.toUpperCase()]
  if (!password) throw new Error('Missing isolated browser test credentials.')
  await page.getByLabel('Work email').fill(roles[role])
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Sign in to workspace' }).click()
  await expect(page.getByRole('navigation', { name: 'Main navigation' })).toBeVisible({ timeout: 30000 })
}

function watchProduction(page: Page) {
  const failures: string[] = []
  page.on('pageerror', () => failures.push('Unhandled page exception'))
  page.on('console', message => {
    if (message.type() === 'error' && /CORS policy|Content Security Policy|Failed to fetch/i.test(message.text())) {
      failures.push(message.text().replace(/data:[^\s'"<>]+/g, 'data:[redacted]').replace(/\?[^\s'"<>]+/g, '?[redacted]').slice(0, 350))
    }
  })
  page.on('request', request => {
    if (['localhost', '127.0.0.1', '[::1]'].includes(new URL(request.url()).hostname)) {
      failures.push('Browser attempted a local endpoint')
    }
  })
  return failures
}

test('hosted technician uses managed data and scoped retrieval', async ({ page }) => {
  const failures = watchProduction(page)
  await page.goto('/inventory')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible()
  expect(await page.evaluate(() => window.isSecureContext)).toBe(true)
  await page.getByLabel('Work email').fill(roles.technician)
  await page.getByLabel('Password', { exact: true }).fill('invalid-hosting-probe')
  await page.getByRole('button', { name: 'Sign in to workspace' }).click()
  await expect(page.getByText(/Sign-in failed/)).toBeVisible()

  await login(page, 'technician')
  const dashboard = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/dashboard' && response.ok())
  await page.goto('/overview')
  await dashboard
  await expect(page.getByRole('heading', { name: /Welcome,/ })).toBeVisible()
  await expect(page.getByText('WOW Moment of the Day', { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByRole('heading', { name: /Welcome,/ })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Supervisor Approvals' })).toHaveCount(0)

  await page.goto('/inventory')
  await expect(page.getByRole('heading', { name: 'Inventory Management' })).toBeVisible()
  await page.getByRole('textbox', { name: 'Search spare parts' }).fill('SP-006')
  await page.getByRole('button', { name: /SP-006/ }).first().click()
  await page.getByRole('combobox', { name: 'Warehouse', exact: true }).selectOption('wh-a-01')
  await expect(page.locator('.stock-list')).toContainText('WH-A-01')

  const maintenance = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/equipment/a-c-07/history' && response.ok())
  await page.goto('/live')
  await expect(page.getByRole('heading', { name: 'Bhasha Live', exact: true })).toBeVisible()
  const live = process.env.BK_HOSTED_BOUNDED_LIVE === '1'
  if (live) {
    await expect(page.getByRole('button', { name: 'Start native voice' })).toBeVisible()
  } else {
    await page.getByRole('button', { name: 'Start microphone' }).click()
    await expect(page.getByRole('status').filter({ hasText: 'Listening · local microphone' })).toBeVisible()
    await page.getByRole('button', { name: 'Stop microphone' }).click()
    await page.getByRole('checkbox', { name: 'Use mock text agent' }).check()
  }
  await page.getByLabel('Type a request').fill('C-07 conveyor overheating')
  await page.getByRole('button', { name: live ? 'Search request' : 'Ask agent' }).click()
  await maintenance
  if (!live) await expect(page.getByRole('list', { name: 'Agent tool activity' })).toContainText(/Knowledge retrieved/i)
  await page.getByRole('button', { name: /Conveyor Overheating Response SOP/ }).first().click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await page.goto('/settings')
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page).toHaveURL(/\/login$/)
  expect(failures).toEqual([])
  await page.goto('/overview')
  await expect(page).toHaveURL(/\/login$/)
})

test('hosted supervisor can open the approval queue', async ({ page }) => {
  const failures = watchProduction(page)
  await page.goto('/login')
  await login(page, 'supervisor')
  await page.getByRole('link', { name: 'Supervisor Approvals' }).click()
  await expect(page.getByRole('heading', { name: /Supervisor Approvals/ })).toBeVisible()
  expect(failures).toEqual([])
})

test('hosted administrator login retains the role boundary', async ({ page }) => {
  const failures = watchProduction(page)
  await page.goto('/login')
  await login(page, 'administrator')
  await expect(page.getByRole('link', { name: 'Supervisor Approvals' })).toHaveCount(0)
  await page.goto('/settings')
  await expect(page.getByRole('heading', { name: 'Settings' })).toBeVisible()
  await expect(page.getByText('Administrator', { exact: true }).first()).toBeVisible()
  expect(failures).toEqual([])
})

test('hosted procurement deep link loads managed requisitions', async ({ page }) => {
  const failures = watchProduction(page)
  await page.goto('/procurement')
  await expect(page).toHaveURL(/\/login$/)
  const requisitions = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/v1/procurement-requests' && response.ok())
  await login(page, 'technician')
  await expect(page).toHaveURL(/\/procurement$/)
  await expect(page.getByRole('heading', { name: 'Procurement & Spare Parts Requisition' })).toBeVisible()
  await requisitions
  await expect(page.getByRole('textbox', { name: 'Search records' })).toBeVisible()
  expect(failures).toEqual([])
})

test('hosted work orders and transfers load scoped records', async ({ page }) => {
  const failures = watchProduction(page)
  await page.goto('/login')
  await login(page, 'technician')
  for (const [link, heading] of [
    ['Work Orders', 'Work Orders & Maintenance Tickets'],
    ['Stock Transfers', 'Stock Transfers'],
  ]) {
    await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: link, exact: true }).click()
    await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible()
    await expect(page.getByRole('textbox', { name: 'Search records' })).toBeVisible()
  }
  expect(failures).toEqual([])
})

test('hosted workspace opens the mock correction verification receipt', async ({ page }) => {
  const receipt = process.env.BK_CORRECTION_PROBE_RECEIPT
  test.skip(!receipt, 'Requires the isolated cloud mock correction receipt.')
  if (!receipt) return
  await page.goto('/login')
  await login(page, 'technician')
  await page.goto(`/work-orders?record=${encodeURIComponent(receipt)}`)
  const record = page.getByRole('dialog')
  await expect(record).toContainText('P011.2.3 deterministic correction verification')
  await expect(record).toContainText('C-08')
})

async function syntheticMicrophone(page: Page, fixtures: string[]) {
  await page.addInitScript((clips: string[]) => {
    const original = AudioBufferSourceNode.prototype.start
    AudioBufferSourceNode.prototype.start = function (when?: number, offset?: number, duration?: number) {
      if (this.buffer?.sampleRate === 24000 && this.buffer.getChannelData(0).some(value => value !== 0)) {
        document.documentElement.dataset.nativePlayback = 'pcm24k'
      }
      return original.call(this, when, offset, duration)
    }
    let mic: AudioContext | undefined
    let destination: MediaStreamAudioDestinationNode | undefined
    navigator.mediaDevices.getUserMedia = async () => {
      mic = new AudioContext()
      destination = mic.createMediaStreamDestination()
      await mic.resume()
      return destination.stream
    }
    const browser = window as unknown as { playSyntheticSpeech(index: number): Promise<void> }
    browser.playSyntheticSpeech = async index => {
      if (!mic || !destination) throw new Error('Synthetic microphone unavailable.')
      const source = mic.createBufferSource()
      source.buffer = await mic.decodeAudioData(Uint8Array.from(atob(clips[index]), c => c.charCodeAt(0)).buffer)
      source.connect(destination)
      await new Promise<void>(resolve => { source.onended = () => resolve(); source.start() })
    }
  }, fixtures.map(file => readFileSync(file).toString('base64')))
  return (index: number) => page.evaluate(i =>
    (window as unknown as { playSyntheticSpeech(index: number): Promise<void> }).playSyntheticSpeech(i), index)
}

test('native hosted voice returns audio and a cited SOP', async ({ page }) => {
  const fixture = process.env.BK_HOSTING_NATIVE_AUDIO
  test.skip(!fixture, 'Only run within the approved cloud Gemini allowance.')
  if (!fixture) return
  const failures = watchProduction(page)
  const frames: string[] = []
  const speak = await syntheticMicrophone(page, [fixture])
  page.on('websocket', socket => {
    if (new URL(socket.url()).pathname !== '/api/v1/ws/voice') return
    socket.on('framereceived', ({ payload }) => {
      if (typeof payload === 'string') frames.push(JSON.parse(payload).type)
    })
  })
  await page.goto('/live')
  await login(page, 'technician')
  await page.getByRole('combobox', { name: 'Preferred language' }).selectOption(process.env.BK_HOSTING_LANGUAGE || 'English')
  await page.getByRole('combobox', { name: 'Equipment', exact: true }).selectOption('a-c-07', { timeout: 15000 })
  await page.getByRole('button', { name: 'Start native voice' }).click()
  await expect.poll(() => frames.includes('input.ready'), { timeout: 20000 }).toBe(true)
  await speak(0)
  await page.getByRole('button', { name: 'Finish speaking' }).click()
  await expect.poll(() => frames.includes('turn.completed'), { timeout: 45000 }).toBe(true)
  expect(frames).toContain('audio.out')
  await expect(page.locator('html')).toHaveAttribute('data-native-playback', 'pcm24k')
  expect(frames).toContain('knowledge.citations')
  expect(frames).toContain('agent.activity')
  expect(frames).not.toContain('error')
  expect(failures).toEqual([])
})

test('native hosted work order corrects C-07 to C-08', async ({ page }) => {
  const initial = process.env.BK_HOSTING_INITIAL_AUDIO
  const correction = process.env.BK_HOSTING_CORRECTION_AUDIO
  test.skip(!initial || !correction, 'Only run within the approved cloud Gemini allowance.')
  if (!initial || !correction) return
  test.setTimeout(160000)
  const speak = await syntheticMicrophone(page, [initial, correction])
  type ActionFrame = { id: string; kind: string; payload_hash: string; payload: { equipment_id: string } }
  const actions: ActionFrame[] = []
  let playbackStopMs: number | undefined
  let sourceCount = 0
  let backend = ''
  let bearer = ''
  page.on('request', async request => {
    const url = new URL(request.url())
    if (url.pathname === '/api/v1/auth/me') {
      backend = url.origin
      bearer = (await request.headerValue('authorization')) ?? ''
    }
  })
  page.on('websocket', socket => {
    if (!socket.url().endsWith('/api/v1/ws/voice')) return
    socket.on('framereceived', ({ payload }) => {
      if (typeof payload !== 'string') return
      const frame = JSON.parse(payload)
      if (frame.type === 'action.updated') actions.push(frame.payload.action)
      if (frame.type === 'knowledge.citations') sourceCount += frame.payload.citations.length
    })
    socket.on('framesent', ({ payload }) => {
      if (typeof payload !== 'string') return
      const frame = JSON.parse(payload)
      if (frame.type === 'input.barge') playbackStopMs = frame.payload.playback_stop_ms
    })
  })
  await page.goto('/live')
  await login(page, 'technician')
  await expect.poll(() => Boolean(backend && bearer)).toBe(true)
  const stockUrl = `${backend}/api/v1/inventory?plant_id=plant-a&part_id=sp-006&warehouse_id=wh-a-01`
  const stockBefore = await page.request.get(stockUrl, { headers: { Authorization: bearer } })
  expect(stockBefore.status()).toBe(200)
  const balance = await stockBefore.json()
  await page.getByRole('combobox', { name: 'Preferred language' }).selectOption('English')
  const equipment = page.getByRole('combobox', { name: 'Equipment', exact: true })
  await equipment.selectOption('a-c-07', { timeout: 15000 })
  await page.getByLabel('Interrupt by speaking').check()
  await page.getByLabel('Allow one proposal').check()
  await page.getByRole('button', { name: 'Start native voice' }).click()
  const finish = page.getByRole('button', { name: 'Finish speaking' })
  await expect(finish).toBeVisible({ timeout: 20000 })
  await speak(0)
  await finish.click()
  await expect.poll(() => actions.some(action => action.payload.equipment_id === 'a-c-07'), { timeout: 35000 }).toBe(true)
  await expect(page.getByText('Speaking', { exact: true }).first()).toBeVisible({ timeout: 12000 })
  await speak(1)
  await expect(equipment).toHaveValue('a-c-08', { timeout: 40000 })
  await expect.poll(() => actions.some(action => action.payload.equipment_id === 'a-c-08'), { timeout: 32000 }).toBe(true)
  expect(playbackStopMs).toBeDefined()
  const previous = actions.find(action => action.payload.equipment_id === 'a-c-07')!
  const corrected = actions.find(action => action.payload.equipment_id === 'a-c-08')!
  expect(previous.kind).toBe('work_order')
  expect(corrected.kind).toBe('work_order')
  expect(backend && bearer).toBeTruthy()
  const stale = await page.request.post(`${backend}/api/v1/actions/${previous.id}/confirm`, {
    headers: { Authorization: bearer, 'Idempotency-Key': crypto.randomUUID() },
    data: { decision: 'confirm', context_version: 0, payload_hash: previous.payload_hash },
  })
  expect(stale.status()).toBe(409)
  const response = page.waitForResponse(reply => reply.url().endsWith(`/actions/${corrected.id}/confirm`))
  const request = page.waitForRequest(item => item.url().endsWith(`/actions/${corrected.id}/confirm`) && item.method() === 'POST')
  await page.getByRole('button', { name: 'Confirm request' }).click()
  const confirmed = await response
  expect(confirmed.status()).toBe(200)
  const commit = await confirmed.json()
  await expect(page.getByRole('region', { name: 'Execution receipt' })).toBeVisible()
  const original = await request
  const replay = await page.request.post(original.url(), {
    headers: { Authorization: bearer, 'Idempotency-Key': (await original.headerValue('idempotency-key'))! },
    data: original.postDataJSON(),
  })
  expect(replay.status()).toBe(200)
  expect((await replay.json()).receipt.record_id).toBe(commit.receipt.record_id)
  const record = await page.request.get(`${backend}/api/v1/work-orders/${commit.receipt.record_id}`, {
    headers: { Authorization: bearer },
  })
  expect(record.status()).toBe(200)
  expect((await record.json()).payload.equipment_id).toBe('a-c-08')
  await page.goto('/overview')
  await expect(page.getByText(commit.receipt.record_id, { exact: true }).first()).toBeVisible()
  const stockAfter = await page.request.get(stockUrl, { headers: { Authorization: bearer } })
  expect(stockAfter.status()).toBe(200)
  expect(await stockAfter.json()).toEqual(balance)
  console.log(`Synthetic work-order receipt ${commit.receipt.record_id}; browser playback stop ${playbackStopMs} ms. Sources: ${sourceCount}.`)
})
