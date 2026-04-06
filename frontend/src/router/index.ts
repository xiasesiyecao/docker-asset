import { createRouter, createWebHistory } from 'vue-router'
import { isAuthenticated } from '../auth'
import LoginView from '../views/LoginView.vue'
import AssetListView from '../views/AssetListView.vue'
import AssetFormView from '../views/AssetFormView.vue'
import AssetDetailView from '../views/AssetDetailView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/assets' },
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/assets', component: AssetListView },
    { path: '/assets/new', component: AssetFormView },
    { path: '/assets/:id/edit', component: AssetFormView },
    { path: '/assets/:id', component: AssetDetailView }
  ]
})

router.beforeEach((to) => {
  if (to.path === '/login' && isAuthenticated()) {
    return '/assets'
  }
  if (!to.meta.public && !isAuthenticated()) {
    return {
      path: '/login',
      query: {
        redirect: to.fullPath
      }
    }
  }
})

export default router
