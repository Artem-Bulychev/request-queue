import { api } from './api'
import type {
  RequestCreate,
  RequestItem,
  RequestList,
  RequestListParams,
} from '../types/request'

export async function fetchRequests(params: RequestListParams): Promise<RequestList> {
  const response = await api.get<RequestList>('/requests', { params })
  return response.data
}

export async function fetchRequest(id: string): Promise<RequestItem> {
  const response = await api.get<RequestItem>(`/requests/${encodeURIComponent(id)}`)
  return response.data
}

export async function createRequest(payload: RequestCreate): Promise<RequestItem> {
  const response = await api.post<RequestItem>('/requests', payload)
  return response.data
}
