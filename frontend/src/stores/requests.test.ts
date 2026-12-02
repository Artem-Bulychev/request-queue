import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import type { RequestItem, RequestList } from '../types/request'
import { useRequestsStore } from './requests'
import { createRequest, fetchRequests } from '../services/requests'

vi.mock('../services/requests', () => ({
  createRequest: vi.fn(),
  fetchRequest: vi.fn(),
  fetchRequests: vi.fn(),
}))

const request: RequestItem = {
  id: 'a0cc6404-7cb7-4b2b-b9f0-d14b6269e219',
  title: 'Не работает вход',
  description: 'Не удаётся войти в аккаунт',
  status: 'queued',
  error_message: null,
  category: null,
  created_at: '2026-12-02T10:00:00Z',
  updated_at: '2026-12-02T10:00:00Z',
}

const page: RequestList = {
  items: [request],
  total: 1,
  limit: 10,
  offset: 0,
}

describe('requests store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('loads a filtered page from the API', async () => {
    vi.mocked(fetchRequests).mockResolvedValue(page)
    const store = useRequestsStore()
    store.setStatusFilter('queued')

    await store.loadList()

    expect(fetchRequests).toHaveBeenCalledWith({
      status: 'queued',
      limit: 10,
      offset: 0,
      created_order: 'desc',
    })
    expect(store.items).toEqual([request])
    expect(store.total).toBe(1)
  })

  it('toggles creation date order and reloads in ascending order', async () => {
    vi.mocked(fetchRequests).mockResolvedValue(page)
    const store = useRequestsStore()

    store.toggleCreatedOrder()
    await store.loadList()

    expect(fetchRequests).toHaveBeenCalledWith({
      limit: 10,
      offset: 0,
      created_order: 'asc',
    })
  })

  it('creates a request and refreshes the list', async () => {
    vi.mocked(createRequest).mockResolvedValue(request)
    vi.mocked(fetchRequests).mockResolvedValue(page)
    const store = useRequestsStore()

    const created = await store.create({
      title: request.title,
      description: request.description,
    })

    expect(createRequest).toHaveBeenCalledWith({
      title: request.title,
      description: request.description,
    })
    expect(fetchRequests).toHaveBeenCalledOnce()
    expect(created).toEqual(request)
    expect(store.items).toEqual([request])
  })

  it('surfaces a network error without clearing the current page', async () => {
    vi.mocked(fetchRequests).mockRejectedValue(new Error('offline'))
    const store = useRequestsStore()
    store.items = [request]

    await store.loadList(true)

    expect(store.items).toEqual([request])
    expect(store.listError).toContain('Не удалось выполнить запрос')
  })
})
