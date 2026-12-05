import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'

const password = () => process.env.BHASHA_DEMO_PASSWORD ??
  readFileSync(new URL('../../.tools/demo-password.txt', import.meta.url), 'utf8').trim()
const technician = 'emp-001@bhashakarya.example'
const supervisor = 'emp-004@bhashakarya.example'

test('real barge-in corrects the live proposal and records a new receipt', async ({ page }, info) => {
  test.skip(process.env.BK_BARGE_LIVE !== '1','Opt-in live Gemini with test-generated microphone audio.')
  test.setTimeout(180_000)
  const correctionEvents: Array<{ name:string; payload:unknown }> = []
  page.on('websocket', socket => {
    if (!socket.url().endsWith('/api/v1/ws/voice')) return
    socket.on('framereceived', ({ payload }) => {
      const frame = JSON.parse(payload.toString())
      if (frame.payload?.generation === 2 && (frame.type === 'context.updated' ||
          (frame.type.startsWith('transcript') && frame.payload.speaker === 'user'))) {
        correctionEvents.push({ name:frame.type,payload:frame.payload })
      }
    })
    socket.on('framesent', ({ payload }) => {
      const frame = JSON.parse(payload.toString())
      if (frame.type === 'input.barge') correctionEvents.push({ name:frame.type,payload:{
        playback_stop_ms:frame.payload.playback_stop_ms,speech_onset_stop_ms:frame.payload.speech_onset_stop_ms } })
    })
  })
  const sensor = process.env.BK_BARGE_SENSOR === '1'
  const samples = [sensor ? 'sensor' : 'initial','correction'].map(name => readFileSync(
    new URL(`../../.tools/p008-5-${name}.wav`,import.meta.url)).toString('base64'))
  await page.addInitScript(async ({ clips }) => {
    let mic: AudioContext | undefined
    let output: MediaStreamAudioDestinationNode | undefined
    const injection = window as unknown as { speak(index: number): Promise<void> }
    navigator.mediaDevices.getUserMedia = async () => {
      mic = new AudioContext()
      output = mic.createMediaStreamDestination()
      await mic.resume()
      return output.stream
    }
    injection.speak = async index => {
      if (!mic || !output) throw new Error('Test microphone is not connected.')
      const source = mic.createBufferSource()
      source.buffer = await mic.decodeAudioData(Uint8Array.from(atob(clips[index]),character => character.charCodeAt(0)).buffer)
      source.connect(output)
      await new Promise<void>(resolve => { source.onended=()=>resolve(); source.start() })
    }
  },{ clips:samples })
  await signIn(page)
  await page.goto('/live')
  await page.getByRole('combobox',{name:'Preferred language'}).selectOption('English')
  const equipment = page.getByRole('combobox',{name:'Equipment',exact:true})
  await equipment.selectOption('a-c-07')
  await page.getByLabel('Interrupt by speaking').check()
  await page.getByLabel('Allow one proposal').check()
  await page.getByRole('button',{name:'Start native voice'}).click()
  await expect(page.getByRole('button',{name:'Finish speaking'})).toBeVisible({ timeout:20_000 })
  const speak = (index: number) => page.evaluate(i =>
    (window as unknown as { speak(index: number): Promise<void> }).speak(i),index)
  await speak(0)
  await page.getByRole('button',{name:'Finish speaking'}).click()
  if (sensor) await expect(page.getByRole('heading',{name:'Stock transfer',exact:true})).toBeVisible({timeout:45_000})
  await expect(page.getByText('Speaking',{exact:true}).first()).toBeVisible({ timeout:45_000 })
  await speak(1)
  await expect(page.getByText(/Playback stopped after speech/)).toBeVisible()
  try {
    await expect(page.getByText(/Previous proposal invalidated/)).toBeVisible({ timeout:40_000 })
  } finally {
    console.log('Barge-in browser evidence',JSON.stringify(correctionEvents))
  }
  await expect(equipment).toHaveValue('a-c-08')
  const confirm = page.getByRole('button',{name:'Confirm request'})
  await expect(confirm).toBeEnabled({ timeout:40_000 })
  await confirm.click()
  await expect(page.getByRole('region',{name:'Execution receipt'})).toBeVisible()
  await page.screenshot({path:info.outputPath('live-corrected-receipt.png'),fullPage:true})
  await page.goto('/overview')
  await expect(page.getByText('Context corrections')).toBeVisible()
  await page.getByText('Workflow timeline').click()
  await expect(page.getByText('action invalidated',{exact:true})).toBeVisible()
  await page.screenshot({path:info.outputPath('live-corrected-timeline.png'),fullPage:true})
  await page.getByRole('link',{name:'View workflow record'}).click()
  await expect(page.getByText(/sp-006/i).first()).toBeVisible()
})

async function signIn(page: Page, email = technician) {
  await page.goto('/login?entry=demo')
  await page.getByLabel('Work email').fill(email)
  await page.getByLabel('Password', { exact:true }).fill(password())
  await page.getByRole('button',{ name:'Sign in to workspace' }).click()
  await expect(page.getByRole('heading',{ name:/Welcome,/ })).toBeVisible()
  await expect(page.getByText('Assets in this plant')).toBeVisible()
}

async function draftOrder(page: Page, issue: string) {
  await page.goto('/work-orders?new=1')
  const drawer = page.getByRole('dialog')
  await drawer.getByLabel('Equipment').selectOption('a-c-07')
  await drawer.getByLabel('Issue').fill(issue)
  await drawer.getByRole('button',{ name:'Prepare proposal' }).click()
  await expect(drawer.getByRole('button',{ name:'Confirm request' })).toBeVisible()
  return drawer
}

test('protected routes, navigation, light theme and mobile layout', async ({ page }, info) => {
  await page.goto('/inventory')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading',{name:'Welcome back'})).toBeVisible()
  await page.screenshot({ path:info.outputPath('login-desktop.png') })
  await signIn(page)
  await page.screenshot({ path:info.outputPath('overview-desktop.png'),fullPage:true })
  const nav = page.getByRole('navigation',{ name:'Main navigation' })
  const liveLink = nav.getByRole('link',{name:'Bhasha Live',exact:true})
  await liveLink.focus()
  await expect(liveLink).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading',{name:'Bhasha Live',exact:true})).toBeVisible()
  for (const [link,heading] of [
    ['Bhasha Live','Bhasha Live'], ['Knowledge Base','Enterprise Knowledge Base'], ['Inventory','Inventory Management'],
    ['Work Orders','Work Orders & Maintenance Tickets'], ['Stock Transfers','Stock Transfers'],
    ['Procurement','Procurement & Spare Parts Requisition'], ['Settings','Settings'],
  ]) {
    await nav.getByRole('link',{ name:link,exact:true }).click()
    await expect(page.getByRole('heading',{ name:heading,exact:true })).toBeVisible()
    if (link === 'Bhasha Live') await expect(page.getByText('Local backend connected')).toBeVisible()
    if (link === 'Knowledge Base') await expect(page.getByRole('button',{name:/Conveyor Overheating Response SOP/}).first()).toBeVisible()
    await expect(page.locator('.loader')).toHaveCount(0)
    await page.screenshot({ path:info.outputPath(link.toLowerCase().replaceAll(' ','-')+'-desktop.png'),fullPage:true })
  }
  await page.locator('.page').getByRole('button',{name:'Light',exact:true}).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme','light')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme','light')
  await page.screenshot({ path:info.outputPath('settings-light.png') })
  await page.setViewportSize({ width:390,height:844 })
  await page.getByRole('button',{ name:'Open navigation' }).click()
  await nav.getByRole('link',{ name:'Inventory' }).click()
  await expect(page.getByRole('heading',{name:'Inventory Management'})).toBeVisible()
  await expect(page.getByRole('button',{name:/SP-001/})).toBeVisible()
  const noOverflow = await page.locator('body').evaluate(body => body.scrollWidth <= window.innerWidth + 1)
  expect(noOverflow).toBeTruthy()
  await page.screenshot({ path:info.outputPath('inventory-mobile.png'),fullPage:true })
  await page.goto('/approvals')
  await expect(page.getByText('This queue requires a verified supervisor account.')).toBeVisible()
  await page.goto('/missing-route')
  await expect(page.getByRole('heading',{name:'Page not found'})).toBeVisible()
})

test('work order receipt, cancellation and stock reservation', async ({ page }, info) => {
  await signIn(page)
  const drawer = await draftOrder(page,'P007 isolated conveyor inspection')
  await drawer.getByRole('button',{name:'Confirm request'}).click()
  await expect(drawer.getByRole('region',{name:'Execution receipt'})).toBeVisible()
  await page.screenshot({ path:info.outputPath('work-order-receipt.png') })
  await drawer.getByRole('link',{name:'Open business record'}).click()
  await expect(page.getByRole('heading',{name:'P007 isolated conveyor inspection'})).toBeVisible()
  await expect(page.getByRole('dialog').getByText('Open',{exact:true})).toBeVisible()
  await page.goto('/overview')
  await expect(page.getByRole('row',{name:/P007 isolated conveyor inspection.*Open/})).toBeVisible()
  await expect(page.getByText('No completed workflow with verified timing is available for this plant.')).toBeVisible()
  const second = await draftOrder(page,'P007 isolated cancellation')
  await second.getByRole('button',{name:'Cancel request'}).click()
  await expect(second.getByText('Cancelled',{exact:true})).toBeVisible()
  await page.goto('/inventory')
  await page.getByRole('textbox',{name:'Search spare parts'}).fill('SP-002')
  await expect(page.getByRole('button',{name:/SP-001/})).toHaveCount(0)
  await page.getByRole('button',{name:/SP-002/}).click()
  const warehouse = page.getByRole('combobox',{name:'Warehouse',exact:true})
  await warehouse.selectOption('wh-a-01')
  await expect(page.locator('.stock-list')).toContainText('WH-A-01')
  await expect(page.locator('.stock-list')).not.toContainText('WH-B-01')
  await page.getByRole('button',{name:'Reserve stock',exact:true}).click()
  const reservation = page.getByRole('dialog')
  await reservation.getByLabel('Equipment').selectOption('a-c-07')
  await reservation.getByLabel('Spare part').selectOption('sp-002')
  await reservation.getByLabel('Requested quantity').fill('2')
  await reservation.getByRole('button',{name:'Prepare proposal'}).click()
  await expect(reservation.getByRole('button',{name:'Confirm request'})).toBeVisible()
  const stock = page.waitForResponse(response => response.url().includes('/api/v1/inventory?') && response.url().includes('part_id=sp-002') && response.ok())
  await reservation.getByRole('button',{name:'Confirm request'}).click()
  await expect(reservation.getByRole('region',{name:'Execution receipt'})).toBeVisible()
  const updated = await (await stock).json() as { items: Array<{ warehouse_id: string; available_qty: number }> }
  expect(updated.items.find(row => row.warehouse_id === 'wh-a-01')?.available_qty).toBe(6)
})

test('transfer and procurement require real supervisor approval', async ({ page }, info) => {
  await signIn(page)
  const actions: Array<{ id: string; reject?: boolean }> = []
  for (const workflow of [
    { route:'/transfers', equipment:'a-c-07', part:'sp-001' },
    { route:'/procurement', equipment:'a-p-02', part:'sp-004' },
    { route:'/procurement', equipment:'a-p-02', part:'sp-004', reject:true },
  ]) {
    await page.goto(workflow.route+'?new=1')
    const drawer = page.getByRole('dialog')
    await drawer.getByLabel('Equipment').selectOption(workflow.equipment)
    await drawer.getByLabel('Spare part').selectOption(workflow.part)
    if (workflow.route === '/procurement') await drawer.getByLabel('Reason').fill('P007 isolated stock shortfall')
    const prepared = page.waitForResponse(response => response.request().method() === 'POST' && response.url().endsWith('/api/v1/actions'))
    await drawer.getByRole('button',{name:'Prepare proposal'}).click()
    const body = await (await prepared).json()
    actions.push({ id:body.id,reject:workflow.reject })
    await drawer.getByRole('button',{name:'Confirm request'}).click()
    await expect(drawer.getByText('Awaiting supervisor review.')).toBeVisible()
  }
  await page.goto('/settings')
  await page.getByRole('button',{name:'Sign out'}).click()
  await expect(page).toHaveURL(/\/login$/)
  await page.getByLabel('Work email').fill(supervisor)
  await page.getByLabel('Password',{exact:true}).fill(password())
  await page.getByRole('button',{name:'Sign in to workspace'}).click()
  await expect(page.getByRole('link',{name:'Supervisor Approvals'})).toBeVisible()
  await page.getByRole('link',{name:'Supervisor Approvals'}).click()
  await expect(page.getByRole('heading',{name:/Supervisor Approvals/})).toBeVisible()
  await expect(page.getByRole('button',{name:new RegExp(actions[0].id.slice(0,18))})).toBeVisible()
  await page.screenshot({ path:info.outputPath('approvals-desktop.png'),fullPage:true })
  for (const { id,reject } of actions) {
    await page.getByRole('button',{name:new RegExp(id.slice(0,18))}).click()
    const drawer = page.getByRole('dialog')
    await drawer.getByLabel('Review comment').fill('Verified isolated stock request')
    await drawer.getByRole('button',{name:reject ? 'Reject' : 'Approve',exact:true}).click()
    await drawer.getByRole('button',{name:reject ? 'Confirm rejection' : 'Confirm approval'}).click()
    if (reject) {
      await expect(drawer.getByText('Rejected',{exact:true})).toBeVisible()
      await expect(drawer.getByRole('region',{name:'Execution receipt'})).toHaveCount(0)
    } else {
      await expect(drawer.getByRole('region',{name:'Execution receipt'})).toBeVisible()
      await expect(drawer.getByText('Action executed')).toBeVisible()
    }
    await drawer.getByRole('button',{name:'Close details'}).click()
  }
})

test('text sources, context correction and visible backend failure', async ({ page }) => {
  await signIn(page)
  await page.goto('/live')
  const input = page.getByLabel('Type a request')
  await input.fill('C-07 conveyor overheating')
  await page.getByRole('button',{name:'Search request'}).click()
  await expect(page.getByText('Latest maintenance ticket')).toBeVisible()
  await expect(page.getByRole('button',{name:/Conveyor Overheating Response SOP/}).first()).toBeVisible()
  await page.getByRole('button',{name:/Conveyor Overheating Response SOP/}).first().click()
  await expect(page.getByRole('dialog').getByText('Authorized local document source.')).toBeVisible()
  await expect(page.locator('.source-text')).toContainText('Conveyor Overheating Response SOP')
  await page.getByRole('button',{name:'Close details'}).click()
  await page.getByRole('button',{name:'Prepare work order'}).click()
  await page.getByRole('dialog').getByRole('button',{name:'Prepare proposal'}).click()
  await expect(page.getByRole('button',{name:'Confirm request'})).toBeVisible()
  await page.getByRole('combobox',{name:'Equipment',exact:true}).selectOption('a-c-08')
  await expect(page.getByText('Invalidated',{exact:true})).toBeVisible()
  await expect(page.getByRole('combobox',{name:'Equipment',exact:true})).toHaveValue('a-c-08')
  await expect(page.getByRole('button',{name:'Confirm request'})).toHaveCount(0)
  await page.getByRole('button',{name:'Prepare work order'}).click()
  await expect(page.getByRole('dialog').getByLabel('Issue')).toHaveValue('')
  await page.getByRole('button',{name:'Close details'}).click()
  await page.getByRole('combobox',{name:'Spare part',exact:true}).selectOption('sp-005')
  await page.getByRole('button',{name:'Check recommendation'}).click()
  await expect(page.locator('.decision')).toContainText('Alternative')
  await expect(page.locator('.decision')).toContainText('sp-006')
  const request = '**/api/v1/dashboard?*'
  await page.route(request,route => route.abort())
  await page.goto('/overview')
  await expect(page.getByRole('alert').getByText(/local service could not be reached/)).toBeVisible()
  await expect(page.getByText('Assets in this plant')).toHaveCount(0)
  await expect(page.getByRole('region',{name:'Execution receipt'})).toHaveCount(0)
  await page.unroute(request)
  await page.getByRole('alert').getByRole('button',{name:'Retry'}).click()
  await expect(page.getByText('Assets in this plant')).toBeVisible()
})

test('new conversation, language preference and missing knowledge', async ({ page }) => {
  await signIn(page)
  await page.getByRole('link',{name:'New conversation'}).click()
  await page.getByRole('combobox',{name:'Preferred language'}).selectOption('English')
  await page.getByLabel('Type a request').fill('zqxunindexedglyph qvzwunknownseries')
  await page.getByRole('button',{name:'Search request'}).click()
  await expect(page.getByText('No relevant passages found in this scope.')).toBeVisible()
  await expect(page.locator('.transcript .citation')).toHaveCount(0)
  await page.getByRole('link',{name:'New conversation'}).click()
  await expect(page.getByText('Your typed requests and retrieved passages will appear here.')).toBeVisible()
  await expect(page.getByRole('combobox',{name:'Preferred language'})).toHaveValue('English')
  await expect(page.getByRole('button',{name:'Camera identification unavailable'})).toBeDisabled()
})

test('denied microphone permission preserves the text workflow', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator.mediaDevices,'getUserMedia',{
      value: () => Promise.reject(new DOMException('Test permission denied','NotAllowedError')),
    })
  })
  await signIn(page)
  await page.goto('/live')
  await page.getByRole('button',{name:'Start microphone'}).click()
  await expect(page.getByRole('alert')).toContainText('Microphone permission was denied')
  await expect(page.getByText('Listening · local microphone')).toHaveCount(0)
  await expect(page.getByLabel('Type a request')).toBeEditable()
})

test('mock text agent shows verified tool activity and a source', async ({ page }) => {
  test.skip(process.env.AGENT_PROVIDER === 'gemini_live', 'Run this scenario with the mock provider.')
  await signIn(page)
  await page.goto('/live')
  await page.getByRole('checkbox',{name:'Use mock text agent'}).check()
  await page.getByLabel('Type a request').fill('C-07 conveyor overheating')
  await page.getByRole('button',{name:'Ask agent'}).click()
  await expect(page.getByText('Mock text agent',{exact:true})).toBeVisible()
  await expect(page.getByRole('list',{name:'Agent tool activity'})).toContainText(/Knowledge retrieved/i)
  await page.getByRole('button',{name:/Conveyor Overheating Response SOP/}).first().click()
  await expect(page.getByRole('dialog').getByText('Authorized local document source.')).toBeVisible()
})

test('real Gemini text agent shows scoped source evidence', async ({ page }) => {
  test.skip(process.env.AGENT_PROVIDER !== 'gemini_live', 'Explicit opt-in for real Gemini calls.')
  await signIn(page)
  await page.goto('/live')
  await page.getByRole('checkbox',{name:'Use Gemini for synthetic demo text'}).check()
  await page.getByLabel('Type a request').fill('For C-07 retrieve the conveyor overheating SOP using search_knowledge.')
  await page.getByRole('button',{name:'Ask agent'}).click()
  await expect(page.getByText('Gemini Live · text tools',{exact:true})).toBeVisible({ timeout:45000 })
  await expect(page.getByRole('list',{name:'Agent tool activity'})).toContainText(/Knowledge retrieved/i)
  await page.getByRole('button',{name:/Conveyor Overheating Response SOP/}).first().click()
  await expect(page.getByRole('dialog').getByText('Authorized local document source.')).toBeVisible()
})

test('native audio streams a browser microphone to Gemini and plays the reply', async ({ page, context }) => {
  test.skip(process.env.AGENT_PROVIDER !== 'gemini_live' || !process.env.BK_VOICE_WAV,
    'Explicit opt-in with a synthetic microphone WAV and real Gemini.')
  test.setTimeout(100_000)
  await context.grantPermissions(['microphone'])
  await page.addInitScript(() => {
    const original = AudioBufferSourceNode.prototype.start
    AudioBufferSourceNode.prototype.start = function (when?: number, offset?: number, duration?: number) {
      if (this.buffer?.sampleRate === 24000 && this.buffer.getChannelData(0).some(value => value !== 0)) {
        document.documentElement.dataset.nativePlayback = 'pcm24k'
      }
      return original.call(this,when,offset,duration)
    }
  })
  await signIn(page)
  await page.goto('/live')
  await page.getByRole('combobox',{name:'Preferred language'}).selectOption('English')
  await page.getByRole('combobox',{name:'Equipment',exact:true}).selectOption('a-c-07')
  await expect(page.getByRole('button',{name:'Start native voice'})).toBeEnabled({ timeout:15000 })
  await page.getByRole('button',{name:'Start native voice'}).click()
  const finish = page.getByRole('button',{name:'Finish speaking'})
  await expect(finish).toBeVisible({ timeout:20000 })
  // The fake device streams the fixture in real time, so capture a full phrase before ending input.
  await page.waitForTimeout(10500)
  await finish.click()
  await expect(page.locator('html')).toHaveAttribute('data-native-playback','pcm24k',{ timeout:50000 })
  await expect(page.getByText('Gemini Live · voice',{exact:true})).toBeVisible({ timeout:50000 })
  await expect(page.getByRole('list',{name:'Agent tool activity'})).toContainText(/Equipment identified/i)
  await expect(page.locator('.transcript-user').last()).toContainText(/C\s*[- ]?0?7|C\s+(?:zero|oh)\s+seven/i)
  await expect(page.locator('.transcript-answer').last()).toContainText(/C\s*[- ]?0?7|C\s+(?:zero|oh)\s+seven/i)
  await page.getByRole('button',{name:'Disconnect voice'}).click()
  await expect(page.getByRole('button',{name:'Start native voice'})).toBeVisible()
})

test('real voice work order confirms, speaks the receipt outcome and refreshes Overview', async ({ page, context }) => {
  test.skip(process.env.AGENT_PROVIDER !== 'gemini_live' || process.env.BK_VOICE_WORKFLOW !== 'order',
    'Explicit opt-in with the synthetic work-order audio fixture.')
  test.setTimeout(150_000)
  await context.grantPermissions(['microphone'])
  // The corrected-workflow test uses the first owner and its Overview has priority for that owner's receipt.
  await signIn(page,'emp-002@bhashakarya.example')
  await page.goto('/live')
  await page.getByRole('combobox',{name:'Preferred language'}).selectOption('English')
  await page.getByRole('combobox',{name:'Equipment',exact:true}).selectOption('a-c-07')
  await page.getByRole('checkbox',{name:'Allow one proposal'}).check()
  await page.getByRole('button',{name:'Start native voice'}).click()
  const finish = page.getByRole('button',{name:'Finish speaking'})
  await expect(finish).toBeVisible({ timeout:20000 })
  // The browser's fake capture device emits the synthetic phrase at microphone speed.
  await page.waitForTimeout(Number(process.env.BK_VOICE_CAPTURE_MS || 15000))
  await finish.click()
  const confirm = page.getByRole('button',{name:'Confirm request'})
  await expect(confirm).toBeEnabled({ timeout:60000 })
  await expect(page.getByRole('list',{name:'Agent tool activity'})).toContainText(/Knowledge retrieved/i)
  await expect(page.getByRole('region',{name:'Execution receipt'})).toHaveCount(0)
  const spoken = page.waitForResponse(response => response.url().includes('/voice-ack?') && response.status() === 200,
    { timeout:35000 })
  const committed = page.waitForResponse(response => response.url().endsWith('/confirm') && response.status() === 200)
  await confirm.click()
  const persisted = await (await committed).json()
  await expect(page.getByRole('region',{name:'Execution receipt'})).toContainText(persisted.receipt.record_id)
  const acknowledgement = await spoken
  expect(acknowledgement.headers()['content-type']).toContain('audio/wav')
  const wav = await acknowledgement.body()
  expect(wav.toString('ascii',0,4)).toBe('RIFF')
  expect(wav.readUInt32LE(24)).toBe(24000)
  expect(wav.subarray(44).some(byte => byte !== 0)).toBeTruthy()
  await expect(page.getByLabel('Gemini status acknowledgement')).toBeVisible()
  await page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name:'Overview'}).click()
  await expect(page.getByText('Measured voice workflow · Work order')).toBeVisible()
  await expect(page.getByText(persisted.receipt.record_id,{exact:true})).toBeVisible()
  await page.getByRole('link',{name:'View workflow record'}).click()
  await expect(page.getByRole('dialog')).toContainText(/overheat/i)
})
