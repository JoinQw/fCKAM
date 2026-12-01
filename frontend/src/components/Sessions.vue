<template>
  <div class="container">
    <h2>Мои сессии</h2>
    <button @click="logout" class="logout-btn">Выйти из всех устройств</button>
    <div v-if="loading">Загрузка...</div>
    <ul v-else-if="sessions.length" class="sessions-list">
      <li v-for="session in sessions" :key="session.id" class="session-item">
        <div class="session-info">
          <p><strong>Устройство:</strong> {{ session.user_agent || 'Неизвестно' }}</p>
          <p><strong>IP:</strong> {{ session.ip_address || 'Неизвестно' }}</p>
          <p><strong>Создана:</strong> {{ formatDate(session.created_at) }}</p>
          <p><strong>Истекает:</strong> {{ formatDate(session.expires_at) }}</p>
        </div>
        <button @click="revokeSession(session.id)" class="revoke-btn">Завершить</button>
      </li>
    </ul>
    <p v-else>Активных сессий нет</p>

    <ConfirmationModal
      :show="confirmModal.show"
      :title="confirmModal.title"
      :message="confirmModal.message"
      type="alert"
      confirm-text="OK"
      @confirm="handleConfirm"
      @cancel="handleConfirm"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import ConfirmationModal from './ConfirmationModal.vue'

const sessions = ref([])
const loading = ref(true)
const router = useRouter()

const confirmModal = ref({ show: false, title: '', message: '' })

function showAlert(title, message) {
  confirmModal.value = { show: true, title, message }
}

function handleConfirm() {
  confirmModal.value.show = false
}

const fetchSessions = async () => {
  try {
    const response = await axios.get('/sessions/')
    sessions.value = response.data
  } catch (error) {
    console.error('Ошибка загрузки сессий:', error)
    if (error.response?.status === 401) {
      router.push('/login')
    }
  } finally {
    loading.value = false
  }
}

const revokeSession = async (sessionId) => {
  try {
    await axios.delete(`/sessions/${sessionId}`)
    // Обновляем список после удаления
    await fetchSessions()
  } catch (error) {
    console.error('Ошибка завершения сессии:', error)
    showAlert('Ошибка', 'Не удалось завершить сессию')
  }
}

const logout = async () => {
  try {
    await axios.delete('/sessions/')
  } catch (error) {
    console.error('Ошибка выхода:', error)
  } finally {
    localStorage.clear()
    router.push('/login')
  }
}

const formatDate = (dateString) => {
  if (!dateString) return '—'
  const date = new Date(dateString)
  return date.toLocaleString()
}

onMounted(() => {
  fetchSessions()
})
</script>

<style scoped>
.container {
  max-width: 800px;
  margin: 60px auto;
  padding: 35px 30px;
  background: rgba(20, 0, 30, 0.9);
  backdrop-filter: blur(12px);
  border-radius: 20px;
  border: 3px solid #ff00de;
  animation: pulseGlow 3s ease-in-out infinite, slideIn 0.6s ease-out;
}

h2 {
  text-align: center;
  color: #ffd700;
  animation: neonFlicker 2.5s infinite;
  font-size: 2.5em;
  margin-bottom: 25px;
  letter-spacing: 3px;
  text-transform: uppercase;
  font-weight: bold;
}

.logout-btn {
  display: block;
  width: 100%;
  padding: 14px;
  margin: 20px 0;
  background: linear-gradient(45deg, #ff0055, #ff00de);
  background-size: 200% 200%;
  animation: gradientShift 2s ease infinite;
  color: #fff;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 16px;
  font-weight: bold;
  text-transform: uppercase;
  letter-spacing: 2px;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.logout-btn::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.4);
  transform: translate(-50%, -50%);
  transition: width 0.6s, height 0.6s;
}

.logout-btn:hover::before {
  width: 400px;
  height: 400px;
}

.logout-btn:hover {
  transform: scale(1.03);
  box-shadow: 0 0 25px #ff0055, 0 0 50px rgba(255, 0, 85, 0.6);
}

.sessions-list {
  list-style: none;
  padding: 0;
}

.session-item {
  background: rgba(0, 0, 0, 0.4);
  margin-bottom: 15px;
  padding: 20px;
  border-radius: 12px;
  border: 2px solid #ffd700;
  box-shadow: 0 0 10px rgba(255, 215, 0, 0.3);
  display: flex;
  justify-content: space-between;
  align-items: center;
  transition: all 0.3s ease;
}

.session-item:hover {
  border-color: #ff00de;
  box-shadow: 0 0 20px rgba(255, 0, 222, 0.4);
  transform: translateX(5px);
}

.session-info {
  flex-grow: 1;
}

.session-info p {
  margin: 8px 0;
  font-size: 14px;
  color: #fff;
}

.session-info strong {
  color: #ffd700;
}

.revoke-btn {
  background: linear-gradient(45deg, #ffd700, #ff00de);
  color: #000;
  border: none;
  padding: 10px 20px;
  border-radius: 8px;
  cursor: pointer;
  font-weight: bold;
  text-transform: uppercase;
  letter-spacing: 1px;
  transition: all 0.3s ease;
}

.revoke-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 0 15px #ffd700, 0 0 30px rgba(255, 215, 0, 0.5);
}

p {
  text-align: center;
  color: #fff;
  font-size: 16px;
}

@media (max-width: 768px) {
  .container {
    margin: 20px auto;
    padding: 20px 16px;
  }
  h2 { font-size: 1.6em; }
  .session-item { flex-direction: column; gap: 12px; align-items: stretch; }
  .session-info p { font-size: 13px; }
  .revoke-btn { width: 100%; text-align: center; }
}
</style>
