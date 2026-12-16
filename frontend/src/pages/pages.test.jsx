// Frontend tests: the real routes, with fetch mocked.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import AppRoutes from '../routes'

function json(body, status = 200) {
  return new Response(JSON.stringify(body), { status })
}

function renderAt(path) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[path]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('home', () => {
  it('says there is nothing yet, and that the server is up', async () => {
    const fetch = vi.fn(async () => json({ status: 'ok' }))
    vi.stubGlobal('fetch', fetch)
    renderAt('/')
    expect(screen.getByText(/這裡還沒有任何功能/)).toBeTruthy()
    expect(await screen.findByText('伺服器正常（ok）。')).toBeTruthy()
    expect(fetch.mock.calls[0][0]).toBe('/api/health')
  })

  it('says so when the server cannot serve', async () => {
    // The mirror: a page that showed "正常" whatever came back would pass the
    // test above.
    vi.stubGlobal('fetch', vi.fn(async () => json({ status: 'unavailable' }, 503)))
    renderAt('/')
    expect((await screen.findByRole('alert')).textContent).toContain('503')
  })

  it('marks home as the current section', () => {
    vi.stubGlobal('fetch', vi.fn(async () => json({ status: 'ok' })))
    renderAt('/')
    const current = screen.getAllByRole('link', { current: 'page' })
    expect(current.map((link) => link.textContent)).toEqual(['首頁', '首頁'])
  })
})

describe('not found', () => {
  it('says the page does not exist and offers the way home', () => {
    renderAt('/nowhere')
    expect(screen.getByRole('heading', { name: '找不到這一頁' })).toBeTruthy()
    expect(screen.getByRole('link', { name: '回到首頁' }).getAttribute('href')).toBe('/')
  })
})
