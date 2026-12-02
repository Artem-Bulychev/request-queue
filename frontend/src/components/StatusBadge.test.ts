import { createSSRApp } from 'vue'
import { renderToString } from '@vue/server-renderer'
import { describe, expect, it } from 'vitest'

import StatusBadge from './StatusBadge.vue'

describe('StatusBadge', () => {
  it('shows a localized label and status class', async () => {
    const markup = await renderToString(createSSRApp(StatusBadge, { status: 'processing' }))

    expect(markup).toContain('В обработке')
    expect(markup).toContain('status-badge--processing')
  })
})
