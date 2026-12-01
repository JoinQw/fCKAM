<template>
  <div class="confirm-container">
    <div v-if="loading" class="loading">
      <div class="loader"></div>
      <p>Подтверждение email...</p>
    </div>
    <div v-else-if="success" class="success">
      <h2>✅ Email подтверждён!</h2>
      <p>Перенаправление на страницу входа...</p>
      <router-link to="/login">Перейти сейчас</router-link>
    </div>
    <div v-else class="error">
      <h2>❌ Ошибка подтверждения</h2>
      <p>{{ errorMessage }}</p>
      <router-link to="/login">Вернуться на страницу входа</router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const success = ref(false)
const errorMessage = ref('')

onMounted(async () => {
  const token = route.query.token
  if (!token) {
    errorMessage.value = 'Отсутствует токен подтверждения'
    loading.value = false
    return
  }

  try {
    // Вызываем API бэкенда для подтверждения email
    const response = await axios.get(`/auth/confirm-email?token=${token}`)
    if (response.status === 200) {
      success.value = true
      // Через 2 секунды перенаправляем на страницу входа с параметром confirmed=true
      setTimeout(() => {
        router.push('/login?confirmed=true')
      }, 2000)
    } else {
      errorMessage.value = response.data?.detail || 'Неизвестная ошибка'
    }
  } catch (err) {
    console.error('Ошибка подтверждения:', err)
    errorMessage.value = err.response?.data?.detail || 'Не удалось подтвердить email. Возможно, ссылка устарела или недействительна.'
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.confirm-container {
  max-width: 500px;
  margin: 100px auto;
  padding: 30px;
  background: rgba(0, 0, 0, 0.8);
  border: 2px solid #ff00de;
  border-radius: 16px;
  text-align: center;
  color: #fff;
}
.loader {
  width: 40px;
  height: 40px;
  border: 4px solid rgba(255, 255, 255, 0.3);
  border-top: 4px solid #ff00de;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto 20px;
}
@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
.success h2 {
  color: #00ff88;
}
.error h2 {
  color: #ff4444;
}
a {
  display: inline-block;
  margin-top: 20px;
  padding: 10px 20px;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  color: #000;
  text-decoration: none;
  font-weight: bold;
  border-radius: 8px;
  transition: all 0.3s ease;
}
a:hover {
  transform: scale(1.05);
  box-shadow: 0 0 20px #ff00de;
}
</style>