import { createRouter, createWebHistory } from 'vue-router'

import RequestDetailsPage from '../pages/RequestDetailsPage.vue'
import RequestsPage from '../pages/RequestsPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'requests', component: RequestsPage },
    { path: '/requests/:id', name: 'request-details', component: RequestDetailsPage },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

export default router
