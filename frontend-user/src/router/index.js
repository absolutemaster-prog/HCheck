import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'Login', component: () => import('../views/Login.vue') },
  { path: '/bind', name: 'Bind', component: () => import('../views/BindAccount.vue') },
  { path: '/home', name: 'Home', component: () => import('../views/MyProfile.vue'), meta: { requiresAuth: true } },
  { path: '/upload', name: 'Upload', component: () => import('../views/UploadEvidence.vue'), meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const employeeId = localStorage.getItem('employee_id')
  if (to.meta.requiresAuth && !employeeId) {
    return { name: 'Login' }
  }
})

export default router
