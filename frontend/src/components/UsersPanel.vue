<template>
  <div class="users-panel">
    <!-- Поиск -->
    <div class="search-box">
      <input
        v-model="searchQuery"
        placeholder="🔍 Поиск пользователей..."
        class="search-input"
      />
    </div>

    <!-- Список пользователей -->
    <div class="users-list">
      <div
        v-for="user in filteredUsers"
        :key="user.id"
        class="user-item"
        @click="$emit('select-user', user)"
      >
        <div class="user-avatar">{{ user.username.charAt(0).toUpperCase() }}</div>
        <div class="user-info">
          <div class="user-name">{{ user.username }}</div>
        </div>
        <button class="chat-btn" title="Написать">💬</button>
      </div>

      <div v-if="filteredUsers.length === 0 && !loading" class="empty-state">
        <p>Пользователи не найдены</p>
      </div>

      <div v-if="loading" class="loading-state">Загрузка...</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  users: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false }
})

defineEmits(['select-user'])

const searchQuery = ref('')

const filteredUsers = computed(() => {
  if (!searchQuery.value) return props.users
  const q = searchQuery.value.toLowerCase()
  return props.users.filter(u => u.username.toLowerCase().includes(q))
})
</script>

<style scoped>
.users-panel {
  width: 340px;
  flex-shrink: 0;
  height: 100vh;
  background: linear-gradient(180deg, #1a0008, #12000a);
  border-right: 2px solid #ff0055;
  box-shadow: 5px 0 25px rgba(255, 0, 85, 0.3);
  display: flex;
  flex-direction: column;
}

.search-box { padding: 16px 14px 10px; border-bottom: 2px solid rgba(255, 0, 85, 0.2); }
.search-input {
  width: 100%; padding: 10px 14px; background: rgba(0, 0, 0, 0.6);
  border: 2px solid rgba(255, 0, 85, 0.5); border-radius: 10px;
  color: #fff; font-size: 14px; outline: none; transition: all 0.2s ease;
}
.search-input:focus { border-color: #ffdd00; box-shadow: 0 0 20px rgba(255, 221, 0, 0.3); }
.search-input::placeholder { color: rgba(255, 255, 255, 0.3); }

.users-list { flex: 1; overflow-y: auto; padding: 6px 0; }
.user-item { display: flex; align-items: center; gap: 12px; padding: 12px 14px; cursor: pointer; transition: all 0.15s ease; }
.user-item:hover { background: rgba(255, 0, 85, 0.12); }

.user-avatar {
  width: 44px; height: 44px; border-radius: 50%;
  background: linear-gradient(135deg, #ff0055, #ffdd00);
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 900; color: #000; flex-shrink: 0;
  box-shadow: 0 0 15px rgba(255, 0, 85, 0.5);
}

.user-info { flex: 1; }
.user-name { color: #fff; font-weight: 700; font-size: 15px; }

.chat-btn {
  width: 36px; height: 36px; border-radius: 50%;
  background: rgba(255, 0, 85, 0.2); border: 2px solid rgba(255, 0, 85, 0.5);
  font-size: 16px; cursor: pointer; display: flex; align-items: center;
  justify-content: center; transition: all 0.2s ease; flex-shrink: 0;
}
.chat-btn:hover { background: rgba(255, 0, 85, 0.4); box-shadow: 0 0 15px rgba(255, 0, 85, 0.5); transform: scale(1.1); }

.empty-state, .loading-users { text-align: center; padding: 40px; color: rgba(255, 255, 255, 0.4); }
</style>
