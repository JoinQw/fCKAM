<template>
  <div class="container users-container">
    <h2>👥 Пользователи</h2>
    <input
      v-model="searchQuery"
      placeholder="🔍 Поиск пользователей..."
      class="search-input"
    />
    <div class="users-list">
      <div
        v-for="user in filteredUsers"
        :key="user.id"
        class="user-card"
      >
        <div class="user-avatar">{{ user.username.charAt(0).toUpperCase() }}</div>
        <div class="user-info">
          <div class="user-name">{{ user.username }}</div>
          <div class="user-status" :class="{ online: user.is_active }">
            {{ user.is_active ? 'Активен' : 'Неактивен' }}
          </div>
        </div>
        <button class="message-btn" @click="startChat(user)">
          💬 Написать
        </button>
      </div>
      <div v-if="filteredUsers.length === 0 && !loading" class="empty-users">
        <p>Пользователи не найдены</p>
      </div>
      <div v-if="loading" class="loading-users">Загрузка...</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()
const searchQuery = ref('')
const users = ref([])
const loading = ref(true)

const filteredUsers = computed(() => {
  if (!searchQuery.value) return users.value
  return users.value.filter(u =>
    u.username.toLowerCase().includes(searchQuery.value.toLowerCase())
  )
})

const fetchUsers = async () => {
  loading.value = true
  try {
    const response = await axios.get('/users/')
    users.value = response.data
  } catch (error) {
    console.error('Ошибка загрузки пользователей:', error)
  } finally {
    loading.value = false
  }
}

const startChat = async (user) => {
  try {
    // Ищем существующий чат с этим пользователем
    const chatsResponse = await axios.get('/chats/')
    const myChats = chatsResponse.data
    
    // Ищем чат где только 2 участника: я и этот пользователь
    const existingChat = myChats.find(chat => 
      chat.members.length === 2 && 
      chat.members.includes(user.username)
    )
    
    if (existingChat) {
      router.push(`/chats/${existingChat.id}`)
      return
    }
    
    // Создаём новый чат
    const createResponse = await axios.post('/chats/', {
      name: null,
      user_ids: [user.id]
    })
    
    router.push(`/chats/${createResponse.data.id}`)
  } catch (error) {
    console.error('Ошибка создания чата:', error)
  }
}

onMounted(() => {
  fetchUsers()
})
</script>

<style scoped>
.users-container {
  margin-left: 0;
  max-width: 700px;
}

.search-input {
  width: 100%;
  padding: 14px 18px;
  background: rgba(0, 0, 0, 0.5);
  border: 2px solid rgba(255, 0, 222, 0.5);
  border-radius: 25px;
  color: #fff;
  font-size: 15px;
  outline: none;
  transition: all 0.3s ease;
  margin-bottom: 20px;
}

.search-input:focus {
  border-color: #ffd700;
  box-shadow: 0 0 15px rgba(255, 215, 0, 0.3);
}

.search-input::placeholder {
  color: rgba(255, 255, 255, 0.3);
}

.users-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 18px;
  background: rgba(0, 0, 0, 0.4);
  border: 2px solid rgba(255, 0, 222, 0.3);
  border-radius: 14px;
  transition: all 0.3s ease;
}

.user-card:hover {
  border-color: #ff00de;
  box-shadow: 0 0 20px rgba(255, 0, 222, 0.3);
  transform: translateX(5px);
}

.user-avatar {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: bold;
  color: #000;
  flex-shrink: 0;
  box-shadow: 0 0 15px rgba(255, 0, 222, 0.4);
}

.user-info {
  flex: 1;
}

.user-name {
  color: #fff;
  font-weight: bold;
  font-size: 16px;
}

.user-status {
  color: rgba(255, 255, 255, 0.4);
  font-size: 13px;
  margin-top: 4px;
}

.user-status.online {
  color: #00ff88;
}

.message-btn {
  width: auto;
  padding: 10px 20px;
  margin: 0;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  border: none;
  border-radius: 20px;
  color: #000;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.3s ease;
  font-size: 14px;
}

.message-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 0 20px #ff00de;
}

.empty-users {
  text-align: center;
  padding: 40px;
  color: rgba(255, 255, 255, 0.4);
}

.loading-users {
  text-align: center;
  padding: 40px;
  color: rgba(255, 255, 255, 0.5);
}
</style>
