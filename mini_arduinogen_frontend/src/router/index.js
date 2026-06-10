import { createRouter, createWebHistory } from 'vue-router'
import Login from '../components/LoginPage.vue'
import Register from '../components/RegisterPage.vue'
import FgPassword from '../components/ForgotPasswordPage.vue'
import VerifyOTP from '../components/VerifyOTP.vue'
import ArduinoCodeChat from '../components/ChatPage.vue'

const routes = [
  { path: '/', name: 'Login', component: Login },
  { path: '/register', name: 'Register', component: Register },
  { path: '/fgpassword', name: 'FgPassword', component: FgPassword },
  { path: '/verifyOtp', name: 'VerifyOTP', component: VerifyOTP },
  {
    path: '/chat/:id?',
    name: 'ChatPage',
    component: ArduinoCodeChat,
    meta: { requiresAuth: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = sessionStorage.getItem('access_token')

  if (to.meta.requiresAuth && !token) {
    next('/')
  } else {
    next()
  }
})

export default router