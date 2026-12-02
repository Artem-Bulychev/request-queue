import { defineStore } from 'pinia'

import { getApiErrorMessage } from '../services/api'
import {
  createRequest as createRequestApi,
  fetchRequest,
  fetchRequests,
} from '../services/requests'
import type {
  RequestCreate,
  RequestItem,
  RequestList,
  RequestListParams,
  RequestStatus,
} from '../types/request'

const PAGE_SIZE = 10

export const useRequestsStore = defineStore('requests', {
  state: () => ({
    items: [] as RequestItem[],
    total: 0,
    limit: PAGE_SIZE,
    offset: 0,
    statusFilter: '' as RequestStatus | '',
    createdOrder: 'desc' as 'asc' | 'desc',
    listLoading: false,
    listRefreshing: false,
    listError: '',
    selectedRequest: null as RequestItem | null,
    detailLoading: false,
    detailError: '',
    createLoading: false,
    createError: '',
    listSequence: 0,
    detailSequence: 0,
  }),
  getters: {
    page: (state) => Math.floor(state.offset / state.limit) + 1,
    pageCount: (state) => Math.max(1, Math.ceil(state.total / state.limit)),
  },
  actions: {
    async loadList(silent = false): Promise<void> {
      const sequence = ++this.listSequence
      if (silent && !this.items.length) {
        this.listLoading = true
      } else if (silent) {
        this.listRefreshing = true
      } else {
        this.listLoading = true
      }
      this.listError = ''

      const params: RequestListParams = {
        limit: this.limit,
        offset: this.offset,
        created_order: this.createdOrder,
        ...(this.statusFilter ? { status: this.statusFilter } : {}),
      }

      try {
        const result: RequestList = await fetchRequests(params)
        if (sequence !== this.listSequence) return
        this.items = result.items
        this.total = result.total
      } catch (error: unknown) {
        if (sequence !== this.listSequence) return
        this.listError = getApiErrorMessage(error)
      } finally {
        if (sequence === this.listSequence) {
          this.listLoading = false
          this.listRefreshing = false
        }
      }
    },
    async loadRequest(id: string, silent = false): Promise<void> {
      const sequence = ++this.detailSequence
      if (!silent || !this.selectedRequest || this.selectedRequest.id !== id) {
        this.detailLoading = true
      }
      this.detailError = ''
      try {
        const request = await fetchRequest(id)
        if (sequence !== this.detailSequence) return
        this.selectedRequest = request
      } catch (error: unknown) {
        if (sequence !== this.detailSequence) return
        this.detailError = getApiErrorMessage(error)
      } finally {
        if (sequence === this.detailSequence) {
          this.detailLoading = false
        }
      }
    },
    async create(payload: RequestCreate): Promise<RequestItem | null> {
      this.createLoading = true
      this.createError = ''
      try {
        const created = await createRequestApi(payload)
        this.statusFilter = ''
        this.offset = 0
        await this.loadList()
        return created
      } catch (error: unknown) {
        this.createError = getApiErrorMessage(error)
        return null
      } finally {
        this.createLoading = false
      }
    },
    setStatusFilter(value: RequestStatus | ''): void {
      this.statusFilter = value
      this.offset = 0
    },
    toggleCreatedOrder(): void {
      this.createdOrder = this.createdOrder === 'desc' ? 'asc' : 'desc'
      this.offset = 0
    },
    setPage(page: number): void {
      const safePage = Math.min(Math.max(page, 1), this.pageCount)
      this.offset = (safePage - 1) * this.limit
    },
    clearSelectedRequest(): void {
      this.detailSequence += 1
      this.selectedRequest = null
      this.detailError = ''
      this.detailLoading = false
    },
  },
})
