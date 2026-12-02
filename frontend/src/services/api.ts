import axios from 'axios'
import type { AxiosError } from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  timeout: 10_000,
  headers: { 'Content-Type': 'application/json' },
})

interface ApiValidationError {
  msg?: string
}

interface ApiErrorResponse {
  detail?: string | ApiValidationError[]
}

export function getApiErrorMessage(error: unknown): string {
  if (!axios.isAxiosError<ApiErrorResponse>(error)) {
    return 'Не удалось выполнить запрос. Попробуйте ещё раз.'
  }

  const axiosError: AxiosError<ApiErrorResponse> = error
  if (!axiosError.response) {
    return 'Не удалось связаться с сервером. Проверьте подключение и повторите попытку.'
  }

  const detail = axiosError.response.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item.msg)
      .filter((message): message is string => Boolean(message))
    if (messages.length) {
      return `Проверьте данные: ${messages.join('; ')}`
    }
  }

  if (axiosError.response.status >= 500) {
    return 'На сервере произошла ошибка. Попробуйте позже.'
  }
  return 'Не удалось выполнить запрос. Проверьте данные и повторите попытку.'
}
