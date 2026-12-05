import { describe, expect, it } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { mockFetch, renderPage } from '@/test/utils'
import { TokensPage } from './TokensPage'

const EX = '01JALERTE0000000000000000X'
const ws = { id: 'w1', name: 'W', slug: 'w', created_at: '2026-12-04T00:00:00Z', archived_at: null }
const base = {
  'GET /workspaces/current': ws,
  'GET /auth/me': { role: 'owner', workspace_id: 'w1' },
  'GET /tokens': [],
  'GET /exercises': [{ id: EX, code: 'EX-1', title: 'Crue', state: 'draft' }],
}

describe('TokensPage', () => {
  it('refuses to create an observer token without an exercise (the server would refuse it too) and sends the exercise when picked', async () => {
    const { calls } = mockFetch({ ...base, 'POST /tokens': { status: 201, body: { token: 'obs_x', info: { id: 't1', role: 'observer', label: null, exercise_id: EX, created_at: '2026-12-04T00:00:00Z' } } } })
    renderPage(<TokensPage />, { role: 'owner' })
    const user = userEvent.setup()
    await screen.findByRole('button', { name: /create/i })
    await user.click(screen.getByRole('button', { name: /create/i }))
    expect(await screen.findByText(/must be bound to an exercise/i)).toBeInTheDocument()
    expect(calls.filter((c) => c.method === 'POST')).toHaveLength(0)       // aucune requête partie sans exercice
    await user.selectOptions(screen.getByLabelText(/^exercise$/i), EX)
    await user.click(screen.getByRole('button', { name: /create/i }))
    await waitFor(() => expect(calls.filter((c) => c.method === 'POST')).toHaveLength(1))
    expect(calls.find((c) => c.method === 'POST')?.body).toMatchObject({ role: 'observer', exercise_id: EX })
  })

  it('does not offer the player role (a QR-less player token is minted by seat invitation only)', async () => {
    mockFetch(base)
    renderPage(<TokensPage />, { role: 'owner' })
    await screen.findByRole('button', { name: /create/i })
    expect(screen.queryByRole('option', { name: 'player' })).not.toBeInTheDocument()
  })
})
