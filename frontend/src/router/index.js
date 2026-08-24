import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '../stores/auth'

const adminRoutes = [
  { path: 'dashboard', name: 'AdminDashboard', component: () => import('../views/Dashboard.vue') },
  { path: 'import', name: 'AdminImport', component: () => import('../views/UploadExcel.vue') },
  { path: 'manage/personnel', name: 'AdminPersonnel', component: () => import('../views/ManagePersonnel.vue') },
  { path: 'manage/vaccinations', name: 'AdminVaccinations', component: () => import('../views/ManageVaccinations.vue') },
  { path: 'manage/immunities', name: 'AdminImmunities', component: () => import('../views/ManageImmunities.vue') },
  { path: 'campaigns', name: 'AdminCampaigns', component: () => import('../views/CampaignList.vue') },
  { path: 'campaigns/create', name: 'AdminCampaignCreate', component: () => import('../views/CampaignCreate.vue') },
  { path: 'surveys/:id', name: 'AdminSurveySummary', component: () => import('../views/SurveySummary.vue') },
  { path: 'evidence', name: 'AdminEvidence', component: () => import('../views/EvidenceCheck.vue') },
]

const routes = [
  {
    path: '/',
    component: () => import('../layouts/UserLayout.vue'),
    children: [
      { path: '', redirect: '/login' },
      {
        path: 'login',
        name: 'Login',
        component: () => import('../views/public/Login.vue'),
        meta: { guestOnly: true },
      },
      {
        path: 'bind',
        name: 'BindAccount',
        component: () => import('../views/public/BindAccount.vue'),
        meta: { guestOnly: true },
      },
      {
        path: 'change-password',
        name: 'ChangePassword',
        component: () => import('../views/public/ChangePassword.vue'),
        meta: { requiresAuth: true },
      },
      {
        path: 'me',
        name: 'EmployeeProfile',
        component: () => import('../views/employee/MyProfile.vue'),
        meta: { requiresAuth: true, roles: ['employee', 'admin'] },
      },
      {
        path: 'me/upload',
        name: 'EmployeeUpload',
        component: () => import('../views/employee/UploadEvidence.vue'),
        meta: { requiresAuth: true, roles: ['employee', 'admin'] },
      },
    ],
  },
  {
    path: '/admin',
    component: () => import('../App.vue'),
    meta: { requiresAuth: true, roles: ['admin'] },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      ...adminRoutes,
    ],
  },
  {
    path: '/audit',
    component: () => import('../layouts/AuditLayout.vue'),
    meta: { requiresAuth: true, roles: ['auditor'] },
    children: [
      { path: '', name: 'AuditLog', component: () => import('../views/AuditLog.vue') },
    ],
  },

  // Temporary compatibility redirects while the two frontends are consolidated.
  { path: '/home', redirect: '/me' },
  { path: '/dashboard', redirect: '/admin/dashboard' },
  { path: '/upload', redirect: '/admin/import' },
  { path: '/manage/personnel', redirect: '/admin/manage/personnel' },
  { path: '/manage/vaccinations', redirect: '/admin/manage/vaccinations' },
  { path: '/manage/immunities', redirect: '/admin/manage/immunities' },
  { path: '/campaigns', redirect: '/admin/campaigns' },
  { path: '/campaigns/create', redirect: '/admin/campaigns/create' },
  { path: '/surveys/:id', redirect: (to) => `/admin/surveys/${to.params.id}` },
  { path: '/evidence', redirect: '/admin/evidence' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuth()
  try {
    await auth.load()
  } catch {
    if (to.meta.requiresAuth) return { name: 'Login' }
    return
  }

  const user = auth.state.user
  if (user?.password_must_change && to.name !== 'ChangePassword') {
    return { name: 'ChangePassword' }
  }
  if (to.meta.guestOnly && user) {
    return user.password_must_change
      ? { name: 'ChangePassword' }
      : user.role === 'admin' ? '/admin/dashboard' : user.role === 'auditor' ? '/audit' : '/me'
  }
  if (to.meta.requiresAuth && !user) {
    return { name: 'Login' }
  }
  if (to.meta.roles && user && !to.meta.roles.includes(user.role)) {
    return user.role === 'admin' ? '/admin/dashboard' : user.role === 'auditor' ? '/audit' : '/me'
  }
})

export default router
