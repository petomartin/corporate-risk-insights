import { createRouter, createWebHistory } from 'vue-router'
import HomePage from '../pages/HomePage.vue'
import RiskPage from '../pages/RiskPage.vue'
import CostPage from '../pages/CostPage.vue'
import ModelsPage from '../pages/ModelsPage.vue'
import HistoryPage from '../pages/HistoryPage.vue'
import AnalysisPage from '../pages/AnalysisPage.vue'
import { navigationBusy } from '../composables/useNavigationLock'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: HomePage },
    { path: '/risk', name: 'risk', component: RiskPage },
    { path: '/cost', name: 'cost', component: CostPage },
    { path: '/models', name: 'models', component: ModelsPage },
    { path: '/history', name: 'history', component: HistoryPage },
    { path: '/history/:id', name: 'analysis', component: AnalysisPage, props: true },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.path !== from.path) return { top: 0 }
  },
})

router.beforeEach(() => !navigationBusy.value)
