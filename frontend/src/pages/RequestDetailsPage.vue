<script setup lang="ts">
import { computed, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import StatusBadge from '../components/StatusBadge.vue'
import { useRequestsStore } from '../stores/requests'
import { formatDate, formatRequestId } from '../utils/request'

const route = useRoute()
const router = useRouter()
const store = useRequestsStore()
const requestId = computed(() => String(route.params.id))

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
  await store.loadRequest(requestId.value, true)
  schedulePoll()
}

watch(
  requestId,
  async (id) => {
    if (pollTimer) clearTimeout(pollTimer)
    store.clearSelectedRequest()
    await store.loadRequest(id)
    schedulePoll()
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  disposed = true
  if (pollTimer) clearTimeout(pollTimer)
  store.clearSelectedRequest()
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
        <div class="sidebar-note"><span class="sidebar-note__dot"></span><span>Очередь обращений</span></div>
        <div class="profile">
          <div class="profile__avatar">О</div>
          <div class="profile__details"><strong>Оператор</strong><span>Рабочее пространство</span></div>
          <svg class="profile__more" viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <circle cx="4" cy="10" r="1" fill="currentColor" /><circle cx="10" cy="10" r="1" fill="currentColor" /><circle cx="16" cy="10" r="1" fill="currentColor" />
          </svg>
        </div>
      </div>
    </aside>

    <section class="workspace">
      <header class="topbar">
        <div class="breadcrumbs">
          <RouterLink to="/">Обращения</RouterLink>
          <svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="m6 3 5 5-5 5" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" /></svg>
          <strong>Карточка обращения</strong>
        </div>
        <div class="topbar__right">
          <span class="live-indicator"><span></span>Автообновление статусов</span>
          <button class="avatar-button" type="button" aria-label="Профиль">О</button>
        </div>
      </header>

      <div class="page-content details-content">
        <button class="back-link" type="button" @click="router.push({ name: 'requests' })">
          <svg viewBox="0 0 20 20" fill="none" aria-hidden="true"><path d="m12 5-5 5 5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" /></svg>
          Все обращения
        </button>

        <div v-if="store.detailLoading && !store.selectedRequest" class="details-state" role="status">
          <span class="spinner" aria-hidden="true"></span>
          Загружаем обращение…
        </div>

        <div v-else-if="store.detailError && !store.selectedRequest" class="details-error" role="alert">
          <div class="error-mark">!</div>
          <h1>Не удалось загрузить обращение</h1>
          <p>{{ store.detailError }}</p>
          <button class="button button--primary" type="button" @click="store.loadRequest(requestId)">
            Попробовать снова
          </button>
        </div>

        <template v-else-if="store.selectedRequest">
          <div v-if="store.detailError" class="inline-alert" role="alert">
            <span>Не удалось обновить статус: {{ store.detailError }}</span>
            <button type="button" @click="store.loadRequest(requestId, true)">Повторить</button>
          </div>

          <div class="details-heading">
            <div>
              <p class="eyebrow">ОБРАЩЕНИЕ #{{ formatRequestId(store.selectedRequest.id) }}</p>
              <h1>{{ store.selectedRequest.title }}</h1>
              <p class="details-heading__date">
                Создано {{ formatDate(store.selectedRequest.created_at) }}
              </p>
            </div>
            <StatusBadge :status="store.selectedRequest.status" />
          </div>

          <article class="details-card">
            <div class="details-card__section">
              <div class="details-card__label">Описание</div>
              <p class="request-description">{{ store.selectedRequest.description }}</p>
            </div>

            <div v-if="store.selectedRequest.category" class="details-card__section details-card__category">
              <div class="details-card__label">Категория</div>
              <span class="category-chip">{{ store.selectedRequest.category }}</span>
            </div>

            <div v-if="store.selectedRequest.status === 'failed' && store.selectedRequest.error_message" class="failure-note">
              <div class="failure-note__icon" aria-hidden="true">!</div>
              <div>
                <strong>Не удалось обработать обращение</strong>
                <p>{{ store.selectedRequest.error_message }}</p>
              </div>
            </div>

            <div class="details-card__footer">
              <div class="timestamp">
                <span>Создано</span>
                <strong>{{ formatDate(store.selectedRequest.created_at) }}</strong>
              </div>
              <div class="timestamp">
                <span>Последнее обновление</span>
                <strong>{{ formatDate(store.selectedRequest.updated_at) }}</strong>
              </div>
              <div class="timestamp timestamp--id">
                <span>ID обращения</span>
                <strong>{{ store.selectedRequest.id }}</strong>
              </div>
            </div>
          </article>

          <p class="polling-note"><span class="refresh-dot"></span>Статус обновляется автоматически каждые 2,5 секунды</p>
        </template>
      </div>
    </section>
  </main>
</template>
