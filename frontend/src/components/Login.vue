<template>
  <div class="container">
    <h2>Вход</h2>

    <!-- Сообщение об успешном подтверждении email -->
    <div v-if="confirmed" class="success-message">
      ✅ Email подтверждён! Теперь вы можете войти.
    </div>

    <form @submit.prevent="login">
      <input type="text" v-model="username" placeholder="Username" autocomplete="username" required />
      <input type="password" v-model="password" placeholder="Password" autocomplete="current-password" required />
      <button type="submit">Войти</button>
    </form>
    <p>Нет аккаунта? <router-link to="/register">Зарегистрироваться</router-link></p>
    <p class="error" v-if="errorMsg">{{ errorMsg }}</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import axios from 'axios'

const username = ref('')
const password = ref('')
const errorMsg = ref('')
const confirmed = ref(false)
const router = useRouter()
const route = useRoute()

onMounted(() => {
  if (route.query.confirmed === 'true') {
    confirmed.value = true
    // Убираем параметр из URL
    router.replace({ query: {} })
    // Автоматически скрыть сообщение через 3 секунды
    setTimeout(() => {
      confirmed.value = false
    }, 3000)
  }
})

const login = async () => {
  try {
    const formData = new URLSearchParams()
    formData.append('username', username.value)
    formData.append('password', password.value)
    const response = await axios.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
    if (response.data.access_token) {
      localStorage.setItem('access_token', response.data.access_token)

      try {
        const userResponse = await axios.get('/users/me')
        localStorage.setItem('user_id', userResponse.data.id)
        localStorage.setItem('username', userResponse.data.username)
      } catch (e) {
        localStorage.setItem('username', username.value)
      }

      // Обновляем auth state в App.vue
      if (window.updateAuthState) {
        window.updateAuthState(true)
      }

      // Перенаправляем на чаты
      router.push('/chats')
    }
  } catch (error) {
    const status = error.response?.status
    const errorMap = { 401: 'Неверное имя пользователя или пароль', 403: 'Доступ запрещён', 422: 'Проверьте введённые данные', 429: 'Слишком много попыток. Попробуйте позже.' }
    const detail = error.response?.data?.detail
    if (Array.isArray(detail)) {
      errorMsg.value = errorMap[status] || 'Ошибка входа'
    } else {
      errorMsg.value = detail || errorMap[status] || 'Ошибка входа'
    }
  }
}
</script>

<style scoped>
.success-message {
  background: #00ff88;
  color: #000;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 20px;
  text-align: center;
  font-weight: bold;
  animation: fadeOut 3s forwards;
}

@keyframes fadeOut {
  0% { opacity: 1; }
  70% { opacity: 1; }
  100% { opacity: 0; visibility: hidden; }
}
</style>