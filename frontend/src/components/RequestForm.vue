<script setup lang="ts">
import { ref } from 'vue'

import { useRequestsStore } from '../stores/requests'
import type { RequestItem } from '../types/request'

const emit = defineEmits<{ created: [request: RequestItem] }>()
const store = useRequestsStore()
const title = ref('')
const description = ref('')
const validationMessage = ref('')

async function submitForm(): Promise<void> {
  const cleanTitle = title.value.trim()
  const cleanDescription = description.value.trim()
  validationMessage.value = ''

  if (!cleanTitle || !cleanDescription) {
    validationMessage.value = 'Заполните название и описание обращения.'
    return
  }
  if (cleanTitle.length > 200 || cleanDescription.length > 10_000) {
    validationMessage.value = 'Название — до 200 символов, описание — до 10 000.'
    return
  }

  const created = await store.create({
    title: cleanTitle,
    description: cleanDescription,
  })
  if (created) {
    title.value = ''
    description.value = ''
    emit('created', created)
  }
}
</script>

<template>
  <form class="create-card" @submit.prevent="submitForm">
    <div class="create-card__heading">
      <div>
        <p class="eyebrow">Новое обращение</p>
        <h2>Чем можем помочь?</h2>
      </div>
      <div class="create-card__icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none">
          <path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" />
        </svg>
      </div>
    </div>

    <label class="field">
      <span class="field__label">Название</span>
      <input
        v-model="title"
        name="title"
        maxlength="200"
        placeholder="Например, не получается войти"
        autocomplete="off"
        :disabled="store.createLoading"
        required
      />
    </label>

    <label class="field">
      <span class="field__label">Описание</span>
      <textarea
        v-model="description"
        name="description"
        maxlength="10000"
        rows="3"
        placeholder="Опишите ситуацию подробнее"
        :disabled="store.createLoading"
        required
      ></textarea>
    </label>

    <p v-if="validationMessage" class="form-message form-message--error" role="alert">
      {{ validationMessage }}
    </p>
    <p v-if="store.createError" class="form-message form-message--error" role="alert">
      {{ store.createError }}
    </p>

    <div class="create-card__footer">
      <span class="form-hint">Обработка займёт несколько секунд</span>
      <button class="button button--primary" type="submit" :disabled="store.createLoading">
        <span v-if="store.createLoading" class="spinner spinner--light" aria-hidden="true"></span>
        {{ store.createLoading ? 'Отправляем…' : 'Отправить обращение' }}
      </button>
    </div>
  </form>
</template>
