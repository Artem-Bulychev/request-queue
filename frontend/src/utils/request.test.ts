import { describe, expect, it } from 'vitest'

import { formatRequestCount } from './request'

describe('formatRequestCount', () => {
  it.each([
    [1, '1 обращение'],
    [3, '3 обращения'],
    [5, '5 обращений'],
    [21, '21 обращение'],
  ])('formats %i requests in Russian', (count, expected) => {
    expect(formatRequestCount(count)).toBe(expected)
  })
})
