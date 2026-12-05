// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { ActionCard } from '../components/common/Actions'
import { ThemeSwitch } from '../components/layout/Shell'
import { PreferencesProvider } from '../providers/preferences'
import { api, type Action } from '../services/api'
import { stockCsv, stockStatus } from '../pages/Inventory'

vi.mock('../services/api', () => ({
  ApiError: class extends Error {},
  api: { action:vi.fn(), confirm:vi.fn(), cancel:vi.fn() },
}))

const action: Action = {
  id:'act-demo', owner_uid:'demo-a-01', kind:'work_order', plant_id:'plant-a',
  payload:{ equipment_id:'a-c-07',issue:'Inspection' }, payload_hash:'a'.repeat(64),
  status:'proposed', context_version:0, approval_required:false,
  expires_at:'2099-12-01T10:00:00Z', data_origin:'synthetic',
}
afterEach(() => { cleanup(); vi.clearAllMocks(); localStorage.clear() })

describe('operational safeguards', () => {
  it('classifies missing stock as unknown and leaves quantity blank in CSV', () => {
    const row = { plant_id:'plant-a',warehouse_id:'wh-a-01',part_id:'sp-001',availability:'unknown' } as const
    expect(stockStatus(row)).toBe('unknown')
    expect(stockCsv([row]).split('\r\n')[1]).toContain('"unknown","","",""')
    expect(stockCsv([{ ...row,part_id:'=1+1' }])).toContain('"\'=1+1"')
  })

  it('switches the theme and saves the preference', () => {
    render(<PreferencesProvider><ThemeSwitch /></PreferencesProvider>)
    fireEvent.click(screen.getByRole('button',{name:'Light'}))
    expect(document.documentElement.dataset.theme).toBe('light')
    expect(localStorage.getItem('bk.theme')).toBe('light')
  })

  it('requires explicit confirmation and submits once while pending', async () => {
    const complete = vi.fn()
    let finish!: (value: Action) => void
    vi.mocked(api.confirm).mockReturnValue(new Promise(resolve => { finish = resolve }))
    render(<MemoryRouter><ActionCard action={action} onChange={complete} /></MemoryRouter>)
    expect(api.confirm).not.toHaveBeenCalled()
    const button = screen.getByRole('button',{name:'Confirm request'})
    fireEvent.click(button)
    fireEvent.click(button)
    expect(api.confirm).toHaveBeenCalledTimes(1)
    expect(api.confirm).toHaveBeenCalledWith(action,expect.any(String))
    finish({ ...action,status:'awaiting_approval' })
    await waitFor(() => expect(complete).toHaveBeenCalledWith({ ...action,status:'awaiting_approval' }))
  })

  it('removes confirmation for an invalidated draft', () => {
    render(<MemoryRouter><ActionCard action={{...action,status:'invalidated'}} onChange={vi.fn()} /></MemoryRouter>)
    expect(screen.queryByRole('button',{name:'Confirm request'})).toBeNull()
    expect(screen.getByText(/Prepare a new proposal/)).toBeTruthy()
  })
})
