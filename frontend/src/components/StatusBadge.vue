<script setup lang="ts">
import { computed } from 'vue'

import { statusLabels } from '../utils/request'
import type { RequestStatus } from '../types/request'

const props = defineProps<{ status: RequestStatus }>()
const label = computed(() => statusLabels[props.status])
</script>

<template>
  <span class="status-badge" :class="`status-badge--${status}`">
    <span class="status-badge__dot" aria-hidden="true"></span>
    {{ label }}
  </span>
</template>
