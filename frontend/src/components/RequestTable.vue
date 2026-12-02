<script setup lang="ts">
import { formatDate, formatRequestCount, formatRequestId } from '../utils/request'
import StatusBadge from './StatusBadge.vue'
import type { RequestItem } from '../types/request'

defineProps<{
  items: RequestItem[]
  loading: boolean
  page: number
  pageCount: number
  total: number
  isFiltered: boolean
  createdOrder: 'asc' | 'desc'
}>()

const emit = defineEmits<{
  open: [id: string]
  pageChange: [page: number]
  sortToggle: []
}>()
</script>

<template>
  <div v-if="loading && !items.length" class="table-state" role="status">
    <span class="spinner" aria-hidden="true"></span>
    <span>Загружаем обращения…</span>
  </div>

  <div v-else-if="!items.length" class="table-state table-state--empty">
    <div class="empty-icon" aria-hidden="true">
      <svg viewBox="0 0 48 48" fill="none">
        <path d="M9 14.5A3.5 3.5 0 0 1 12.5 11h23a3.5 3.5 0 0 1 3.5 3.5v19a3.5 3.5 0 0 1-3.5 3.5h-23A3.5 3.5 0 0 1 9 33.5v-19Z" stroke="currentColor" stroke-width="1.8" />
        <path d="M16 20h16M16 27h11" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
      </svg>
    </div>
    <h3>{{ isFiltered ? 'Ничего не найдено' : 'Здесь пока пусто' }}</h3>
    <p>{{ isFiltered ? 'Измените фильтр статуса, чтобы увидеть обращения.' : 'Создайте обращение — оно появится в этом списке.' }}</p>
  </div>

  <template v-else>
    <div class="request-table-wrap">
      <table class="request-table">
        <thead>
          <tr>
            <th>Обращение</th>
            <th>Статус</th>
            <th :aria-sort="createdOrder === 'desc' ? 'descending' : 'ascending'">
              <button
                class="sort-heading"
                type="button"
                :aria-label="`Дата создания: ${createdOrder === 'desc' ? 'сначала новые' : 'сначала старые'}`"
                @click="emit('sortToggle')"
              >
                Дата создания
                <svg
                  viewBox="0 0 16 16"
                  fill="none"
                  aria-hidden="true"
                  :class="{ 'sort-heading__icon--ascending': createdOrder === 'asc' }"
                >
                  <path d="m4 6 4 4 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
            </th>
            <th><span class="sr-only">Действие</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in items" :key="item.id" class="request-row" @click="emit('open', item.id)">
            <td>
              <div class="request-cell">
                <div class="request-cell__icon" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h9A1.5 1.5 0 0 1 16 5.5v9a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 4 14.5v-9Z" stroke="currentColor" stroke-width="1.4" />
                    <path d="M7 8h6M7 11h4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" />
                  </svg>
                </div>
                <div class="request-cell__text">
                  <button class="request-title" type="button" @click.stop="emit('open', item.id)">
                    {{ item.title }}
                  </button>
                  <span class="request-id">#{{ formatRequestId(item.id) }}</span>
                </div>
              </div>
            </td>
            <td><StatusBadge :status="item.status" /></td>
            <td class="request-date">{{ formatDate(item.created_at) }}</td>
            <td class="request-action">
              <button
                class="icon-button"
                type="button"
                :aria-label="`Открыть обращение ${item.title}`"
                @click.stop="emit('open', item.id)"
              >
                <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
                  <path d="m8 5 5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <footer class="table-footer">
      <span class="table-footer__count">
        {{ formatRequestCount(total) }}
      </span>
      <div class="pagination" aria-label="Страницы списка">
        <button
          class="pagination__button"
          type="button"
          aria-label="Предыдущая страница"
          :disabled="page <= 1"
          @click="emit('pageChange', page - 1)"
        >
          <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="m12 5-5 5 5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>
        <span class="pagination__label">{{ page }} / {{ pageCount }}</span>
        <button
          class="pagination__button"
          type="button"
          aria-label="Следующая страница"
          :disabled="page >= pageCount"
          @click="emit('pageChange', page + 1)"
        >
          <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <path d="m8 5 5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </button>
      </div>
    </footer>
  </template>
</template>
