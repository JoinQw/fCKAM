import { createRouter, createWebHistory } from 'vue-router'
import Login from '../components/Login.vue'
import Register from '../components/Register.vue'
import ConfirmEmailChange from '../components/ConfirmEmailChange.vue'
import ConfirmEmail from "@/components/ConfirmEmail.vue"

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: Login, meta: { guest: true } },
  { path: '/register', component: Register, meta: { guest: true } },
  { path: '/confirm-email', component: ConfirmEmail, meta: { guest: true } },
  { path: '/confirm-email-change', component: ConfirmEmailChange, meta: { guest: true } }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Authentication guard
router.beforeEach((to, from, next) => {
  const auth = !!localStorage.getItem('access_token')
  
  // Guest routes (login, register) - only for non-authenticated
  if (to.meta.guest && auth) {
    return next('/chats')
  }
  
  // Protected routes
  if (to.meta.requiresAuth && !auth) {
    return next('/login')
  }
  
  next()
})

export default router
