<template>
  <div class="sessions-panel">
    <div class="sessions-header">
      <h3>🔐 Сессии</h3>
      <button class="logout-all-btn" @click="logoutAll">Выйти везде</button>
    </div>

    <div v-if="loading" class="loading">Загрузка...</div>

    <div v-else-if="sessions.length" class="sessions-list">
      <div
        v-for="session in sessions"
        :key="session.id"
        class="session-card"
        :class="{ current: session.token_jti === currentJti }"
      >
        <div class="session-icon">🖥</div>
        <div class="session-info">
          <div class="session-device">{{ session.user_agent || 'Неизвестное устройство' }}</div>
          <div class="session-meta">
            <span>🌐 {{ session.ip_address || '—' }}</span>
            <span>📅 {{ formatDate(session.created_at) }}</span>
          </div>
        </div>
        <div class="session-badge" v-if="session.token_jti === currentJti">Текущая</div>
        <button
          v-else
          class="revoke-btn"
          @click="$emit('revoke', session.id)"
        >✕</button>
      </div>
    </div>

    <div v-else class="empty-state">
      <p>Нет активных сессий</p>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import axios from 'axios'

const props = defineProps({
  sessions: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false }
})

const emit = defineEmits(['revoke', 'load'])

const currentJti = computed(() => {
  const token = localStorage.getItem('access_token')
  if (!token) return null
  try {
    const parts = token.split('.')
    const payload = JSON.parse(atob(parts[1]))
    return payload.jti
  } catch {
    return null
  }
})

const formatDate = (dateStr) => {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString('ru-RU')
}

const logoutAll = async () => {
  try {
    await axios.delete('/sessions/')
  } catch (error) {
    console.error('Ошибка выхода со всех устройств:', error)
  } finally {
    localStorage.clear()
    window.location.href = '/login'
  }
}

onMounted(() => {
  emit('load')
})
</script>

<style scoped>
.sessions-panel {
  width: 340px;
  flex-shrink: 0;
  height: 100vh;
  background: linear-gradient(180deg, #1a0008, #12000a);
  border-right: 2px solid #ff0055;
  box-shadow: 5px 0 25px rgba(255, 0, 85, 0.3);
  display: flex;
  flex-direction: column;
}

.sessions-header {
  padding: 16px 14px;
  border-bottom: 2px solid rgba(255, 0, 85, 0.2);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.sessions-header h3 {
  color: #ffdd00;
  margin: 0;
  font-size: 16px;
  font-weight: 900;
}

.logout-all-btn {
  padding: 6px 12px;
  background: rgba(255, 0, 85, 0.2);
  border: 2px solid rgba(255, 0, 85, 0.5);
  color: #ff0055;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 900;
  cursor: pointer;
  transition: all 0.2s ease;
  text-transform: uppercase;
}

.logout-all-btn:hover {
  background: #ff0055;
  color: #fff;
  box-shadow: 0 0 15px rgba(255, 0, 85, 0.5);
}

.sessions-list { flex: 1; overflow-y: auto; padding: 10px; }

.session-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  background: rgba(0, 0, 0, 0.4);
  border: 2px solid rgba(255, 0, 85, 0.2);
  border-radius: 10px;
  margin-bottom: 8px;
  transition: all 0.2s ease;
}

.session-card:hover { border-color: #ff0055; box-shadow: 0 0 15px rgba(255, 0, 85, 0.3); }
.session-card.current { border-color: #00ff88; background: rgba(0, 255, 136, 0.05); box-shadow: 0 0 15px rgba(0, 255, 136, 0.3); }

.session-icon { font-size: 22px; flex-shrink: 0; }
.session-info { flex: 1; min-width: 0; }
.session-device { color: #fff; font-size: 13px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.session-meta { color: rgba(255, 255, 255, 0.4); font-size: 11px; margin-top: 3px; display: flex; gap: 10px; }

.session-badge { color: #00ff88; font-size: 11px; font-weight: 900; flex-shrink: 0; }

.revoke-btn {
  width: 28px; height: 28px; border-radius: 50%;
  background: rgba(255, 0, 85, 0.2); border: 2px solid rgba(255, 0, 85, 0.5);
  color: #ff0055; font-size: 14px; font-weight: 900;
  cursor: pointer; display: flex; align-items: center; justify-content: center;
  transition: all 0.2s ease; flex-shrink: 0;
}
.revoke-btn:hover { background: #ff0055; color: #fff; box-shadow: 0 0 15px rgba(255, 0, 85, 0.5); }

.loading, .empty-state { text-align: center; padding: 40px; color: rgba(255, 255, 255, 0.4); }
</style>
