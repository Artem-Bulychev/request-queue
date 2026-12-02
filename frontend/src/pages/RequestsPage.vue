<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'

import RequestForm from '../components/RequestForm.vue'
import RequestTable from '../components/RequestTable.vue'
import { useRequestsStore } from '../stores/requests'
import type { RequestStatus } from '../types/request'

const router = useRouter()
const store = useRequestsStore()
const statuses: Array<{ value: RequestStatus | ''; label: string }> = [
  { value: '', label: 'Все статусы' },
  { value: 'queued', label: 'В очереди' },
  { value: 'processing', label: 'В обработке' },
  { value: 'done', label: 'Завершено' },
  { value: 'failed', label: 'Ошибка' },
]

let pollTimer: ReturnType<typeof setTimeout> | undefined
let disposed = false

function schedulePoll(): void {
  if (disposed) return
  if (pollTimer) clearTimeout(pollTimer)
  pollTimer = setTimeout(() => {
    void refreshAndSchedule()
  }, 2500)
}

async function refreshAndSchedule(): Promise<void> {
  await store.loadList(true)
  schedulePoll()
}

watch(
  () => [store.statusFilter, store.offset, store.createdOrder],
  async () => {
    if (pollTimer) clearTimeout(pollTimer)
    await store.loadList()
    schedulePoll()
  },
)

onMounted(async () => {
  await store.loadList()
  schedulePoll()
})

onBeforeUnmount(() => {
  disposed = true
  if (pollTimer) clearTimeout(pollTimer)
})
</script>

<template>
  <main class="app-shell">
    <aside class="sidebar">
      <RouterLink class="brand" to="/" aria-label="Очередь — главная">
        <span class="brand__mark" aria-hidden="true">
          <svg viewBox="0 0 28 28" fill="none">
            <path d="M5 8h18M5 14h12M5 20h8" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
            <circle cx="21" cy="20" r="3" fill="currentColor" />
          </svg>
        </span>
        <span class="brand__name">Очередь</span>
      </RouterLink>

      <div class="sidebar__label">РАБОЧЕЕ ПРОСТРАНСТВО</div>
      <RouterLink class="sidebar-link sidebar-link--active" to="/">
        <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h9A1.5 1.5 0 0 1 16 5.5v9a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 4 14.5v-9Z" stroke="currentColor" stroke-width="1.5" />
          <path d="M7 8h6M7 11h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
        </svg>
        <span>Обращения</span>
      </RouterLink>

      <div class="sidebar__bottom">
        <div class="sidebar-note">
          <span class="sidebar-note__dot"></span>
          <span>Очередь обращений</span>
        </div>
        <div class="profile">
          <div class="profile__avatar">О</div>
          <div class="profile__details">
            <strong>Оператор</strong>
            <span>Рабочее пространство</span>
          </div>
          <svg class="profile__more" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <circle cx="4" cy="10" r="1" fill="currentColor" />
            <circle cx="10" cy="10" r="1" fill="currentColor" />
            <circle cx="16" cy="10" r="1" fill="currentColor" />
          </svg>
        </div>
      </div>
    </aside>

    <section class="workspace">
      <header class="topbar">
        <div class="breadcrumbs">
          <span>Рабочее пространство</span>
          <svg viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="m6 3 5 5-5 5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
          <strong>Обращения</strong>
        </div>
        <div class="topbar__right">
          <span class="live-indicator"><span></span>Автообновление статусов</span>
          <button class="avatar-button" type="button" aria-label="Профиль">О</button>
        </div>
      </header>

      <div class="page-content">
        <div class="page-heading">
          <div>
            <p class="eyebrow">ПОДДЕРЖКА</p>
            <h1>Обращения</h1>
            <p class="page-heading__description">
              Создавайте обращения и следите за их обработкой в одном месте.
            </p>
          </div>
          <div class="page-heading__meta">
            <span class="refresh-dot"></span>
            Обновлено автоматически
          </div>
        </div>

        <RequestForm @created="(request) => router.push({ name: 'request-details', params: { id: request.id } })" />

        <section class="list-section" aria-labelledby="requests-heading">
          <div class="list-heading">
            <div>
              <h2 id="requests-heading">Все обращения</h2>
              <p>Отслеживайте статус и детали каждого обращения.</p>
            </div>
            <div class="list-controls">
              <label class="filter-control">
                <span class="sr-only">Фильтр по статусу</span>
                <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
                  <path d="M3.5 5h13M6 10h8m-5.5 5h3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
                </svg>
                <select
                  :value="store.statusFilter"
                  @change="store.setStatusFilter(($event.target as HTMLSelectElement).value as RequestStatus | '')"
                >
                  <option v-for="option in statuses" :key="option.value || 'all'" :value="option.value">
                    {{ option.label }}
                  </option>
                </select>
                <svg class="filter-control__chevron" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <path d="m4 6 4 4 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </label>
              <button
                class="button button--secondary refresh-button"
                type="button"
                :disabled="store.listLoading || store.listRefreshing"
                @click="store.loadList(true)"
              >
                <svg :class="{ 'is-spinning': store.listRefreshing }" viewBox="0 0 20 20" fill="none" aria-hidden="true">
                  <path d="M16.5 8A6.5 6.5 0 0 0 5 4.5L3.5 6M3.5 6V2.5M3.5 6H7M3.5 12A6.5 6.5 0 0 0 15 15.5l1.5-1.5m0 0v3.5m0-3.5H13" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
                <span>Обновить</span>
              </button>
            </div>
          </div>

          <div v-if="store.listError" class="inline-alert" role="alert">
            <span>{{ store.listError }}</span>
            <button type="button" @click="store.loadList(true)">Повторить</button>
          </div>

          <div class="table-card">
            <RequestTable
              :items="store.items"
              :loading="store.listLoading"
              :page="store.page"
              :page-count="store.pageCount"
              :total="store.total"
              :is-filtered="Boolean(store.statusFilter)"
              :created-order="store.createdOrder"
              @open="(id) => router.push({ name: 'request-details', params: { id } })"
              @page-change="store.setPage"
              @sort-toggle="store.toggleCreatedOrder"
            />
          </div>
        </section>
      </div>
    </section>
  </main>
</template>
