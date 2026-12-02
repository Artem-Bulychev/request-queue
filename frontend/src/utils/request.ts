import type { RequestStatus } from '../types/request'

export const statusLabels: Record<RequestStatus, string> = {
  queued: 'В очереди',
  processing: 'В обработке',
  done: 'Завершено',
  failed: 'Ошибка',
}

export function formatDate(value: string): string {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value))
}

export function formatRequestId(id: string): string {
  return id.slice(0, 8).toUpperCase()
}

export function formatRequestCount(count: number): string {
  const category = new Intl.PluralRules('ru-RU').select(count)
  const forms: Record<Intl.LDMLPluralRule, string> = {
    zero: 'обращений',
    one: 'обращение',
    few: 'обращения',
    many: 'обращений',
    two: 'обращения',
    other: 'обращения',
  }
  return `${count} ${forms[category]}`
}
