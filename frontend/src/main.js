import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import axios from 'axios'
import './style.css'

// Настройка axios: baseURL через nginx proxy
axios.defaults.baseURL = '/api'

// Настройка axios: добавляем токен в заголовки всех запросов
axios.interceptors.request.use(config => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor: обрабатываем 401 (истекший токен)
axios.interceptors.response.use(
  response => response,
  error => {
    if (error.response && error.response.status === 401) {
      // Токен истек - очищаем и редирект на логин
      localStorage.removeItem('access_token')
      localStorage.removeItem('user_id')
      localStorage.removeItem('username')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

const app = createApp(App)

app.config.errorHandler = (err, instance, info) => {
  console.error('[Global Vue Error]', err, info)
}

window.onunhandledrejection = (event) => {
  console.error('[Unhandled Promise Rejection]', event.reason)
  event.preventDefault()
}

window.onerror = (message, source, lineno, colno, error) => {
  console.error('[Global Error]', message, source, lineno, colno, error)
  return true
}

app.use(router)
app.mount('#app')