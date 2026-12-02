export type RequestStatus = 'queued' | 'processing' | 'done' | 'failed'

export interface RequestItem {
  id: string
  title: string
  description: string
  status: RequestStatus
  error_message: string | null
  category: string | null
  created_at: string
  updated_at: string
}

export interface RequestCreate {
  title: string
  description: string
}

export interface RequestList {
  items: RequestItem[]
  total: number
  limit: number
  offset: number
}

export interface RequestListParams {
  status?: RequestStatus
  limit: number
  offset: number
  created_order: 'asc' | 'desc'
}
