import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../store/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue'),
      meta: { requiresAuth: false }
    },
    {
      path: '/',
      name: 'Home',
      component: () => import('../views/Home.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/stock/:symbol',
      name: 'StockDetail',
      component: () => import('../views/StockDetail.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/backtest',
      name: 'Backtest',
      component: () => import('../views/Backtest.vue'),
      meta: { requiresAuth: true }
    },
    {
      path: '/strategy',
      name: 'Strategy',
      component: () => import('../views/Strategy.vue'),
      meta: { requiresAuth: true }
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  
  // 检查路由是否需要认证
  if (to.meta.requiresAuth) {
    // 需要认证的路由
    // 先检查token是否过期
    if (authStore.token && !authStore.checkTokenExpiry()) {
      // Token已过期，清除认证状态
      authStore.logout()
      next({ name: 'Login', query: { redirect: to.fullPath } })
      return
    }
    
    if (authStore.isLoggedIn) {
      next()
    } else {
      // 未登录，跳转到登录页
      next({ name: 'Login', query: { redirect: to.fullPath } })
    }
  } else {
    // 不需要认证的路由（如登录页）
    if (to.name === 'Login' && authStore.isLoggedIn) {
      // 检查token是否过期
      if (authStore.token && !authStore.checkTokenExpiry()) {
        // Token已过期，清除认证状态，允许访问登录页
        authStore.logout()
        next()
        return
      }
      // 已登录用户访问登录页，重定向到首页
      next({ name: 'Home' })
    } else {
      next()
    }
  }
})

export default router
