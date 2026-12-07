import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/store/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { public: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '工作台', icon: 'Odometer' },
      },
      {
        path: 'projects',
        name: 'Projects',
        component: () => import('@/views/Projects.vue'),
        meta: { title: '项目管理', icon: 'Folder' },
      },
      {
        path: 'projects/:id',
        name: 'ProjectDetail',
        component: () => import('@/views/ProjectDetail.vue'),
        meta: { title: '项目详情', hidden: true },
      },
      {
        path: 'generate',
        name: 'QuickGenerate',
        component: () => import('@/views/QuickGenerate.vue'),
        meta: { title: '快速生成', icon: 'MagicStick' },
      },
      {
        path: 'history',
        name: 'History',
        component: () => import('@/views/History.vue'),
        meta: { title: '生成历史', icon: 'Clock' },
      },
      {
        path: 'tests',
        name: 'Tests',
        component: () => import('@/views/Tests.vue'),
        meta: { title: '测试记录', icon: 'Monitor' },
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人中心', icon: 'User' },
      },
      {
        path: 'admin',
        name: 'Admin',
        component: () => import('@/views/Admin.vue'),
        meta: { title: '系统管理', icon: 'Setting', requireAdmin: true },
      },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || ''} - Dockerfile 生成与优化系统`
  const store = useUserStore()
  if (to.meta.public) {
    if (store.isLoggedIn && (to.name === 'Login' || to.name === 'Register')) {
      return next('/')
    }
    return next()
  }
  if (!store.isLoggedIn) {
    return next('/login')
  }
  if (to.meta.requireAdmin && !store.isAdmin) {
    return next('/')
  }
  next()
})

export default router
