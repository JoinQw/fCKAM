<template>
  <div class="chat-list-panel">
    <!-- Поиск -->
    <div class="search-box">
      <input
        v-model="searchQuery"
        placeholder="🔍 Поиск чатов..."
        class="search-input"
      />
    </div>

    <!-- Список чатов -->
    <div class="chat-list">
      <div
        v-for="chat in filteredChats"
        :key="chat.id"
        class="chat-item"
        :class="{ active: selectedChatId === chat.id }"
        @click="$emit('select-chat', chat.id)"
      >
        <div class="chat-avatar">{{ getAvatar(chat) }}</div>
        <div class="chat-info">
          <div class="chat-top">
            <span class="chat-name">{{ getName(chat) }}</span>
            <span class="chat-time" v-if="chat.last_message_time">{{ formatTime(chat.last_message_time) }}</span>
          </div>
          <div class="chat-bottom">
            <span class="chat-last-msg">{{ chat.displayMessage }}</span>
            <span class="unread-badge" v-if="chat.unread_count">{{ chat.unread_count }}</span>
          </div>
        </div>
      </div>

      <div v-if="filteredChats.length === 0 && !loading" class="empty-state">
        <div class="empty-icon">💬</div>
        <p>Нет чатов</p>
        <p class="hint">Выберите пользователя, чтобы начать чат</p>
      </div>

      <div v-if="loading" class="loading-state">Загрузка...</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  chats: { type: Array, default: () => [] },
  selectedChatId: { type: Number, default: null },
  loading: { type: Boolean, default: false }
})

defineEmits(['select-chat'])

const searchQuery = ref('')

const isEncrypted = (msg) => {
  if (!msg) return false
  // Зашифрованные сообщения обычно длинные и содержат только base64 символы
  return msg.length > 20 && /^[A-Za-z0-9+/=]+$/.test(msg)
}

const getDisplayMessage = (chat) => {
  if (!chat.last_message) return 'Нет сообщений'
  
  if (isEncrypted(chat.last_message)) {
    return '🔒 Зашифровано'
  }
  
  return chat.last_message.substring(0, 50) + (chat.last_message.length > 50 ? '...' : '')
}

const decryptedChats = computed(() => {
  return props.chats.map(chat => ({
    ...chat,
    displayMessage: getDisplayMessage(chat)
  }))
})

const filteredChats = computed(() => {
  if (!searchQuery.value) return decryptedChats.value
  const q = searchQuery.value.toLowerCase()
  return decryptedChats.value.filter(c => {
    const name = c.name || (c.members && c.members.join(', ')) || ''
    return name.toLowerCase().includes(q) ||
           (c.displayMessage && c.displayMessage.toLowerCase().includes(q))
  })
})

const getAvatar = (chat) => {
  if (chat.name) return chat.name.charAt(0).toUpperCase()
  if (chat.members && chat.members.length === 1) return chat.members[0].charAt(0).toUpperCase()
  return 'G'
}

const getName = (chat) => {
  if (chat.name) return chat.name
  if (chat.members && chat.members.length === 1) return chat.members[0]
  if (chat.members) return chat.members.join(', ')
  return 'Чат'
}

const formatTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const now = new Date()
  if (date.toDateString() === now.toDateString()) {
    return date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
}
</script>

<style scoped>
.chat-list-panel {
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

.chat-list { flex: 1; overflow-y: auto; padding: 6px 0; }
.chat-item { display: flex; align-items: center; gap: 12px; padding: 12px 14px; cursor: pointer; transition: all 0.15s ease; }
.chat-item:hover { background: rgba(255, 0, 85, 0.12); }
.chat-item.active { background: linear-gradient(135deg, rgba(255, 0, 85, 0.25), rgba(255, 221, 0, 0.1)); border-left: 3px solid #ff0055; box-shadow: 5px 0 15px rgba(255, 0, 85, 0.3); }

.chat-avatar {
  width: 46px; height: 46px; border-radius: 50%;
  background: linear-gradient(135deg, #ff0055, #ffdd00);
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 900; color: #000; flex-shrink: 0;
  box-shadow: 0 0 15px rgba(255, 0, 85, 0.5);
}

.chat-info { flex: 1; min-width: 0; }
.chat-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }
.chat-name { color: #fff; font-weight: 700; font-size: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.chat-time { color: rgba(255, 221, 0, 0.6); font-size: 12px; flex-shrink: 0; margin-left: 8px; }
.chat-bottom { display: flex; justify-content: space-between; align-items: center; }
.chat-last-msg { color: rgba(255, 255, 255, 0.4); font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.unread-badge {
  background: linear-gradient(135deg, #ff0055, #ff3300); color: #fff; font-size: 11px; font-weight: 900;
  padding: 2px 7px; border-radius: 10px; min-width: 18px; text-align: center; flex-shrink: 0; margin-left: 8px;
  box-shadow: 0 0 10px rgba(255, 0, 85, 0.6);
}

.empty-state { text-align: center; padding: 60px 20px; color: rgba(255, 255, 255, 0.4); }
.empty-icon { font-size: 50px; margin-bottom: 15px; }
.empty-state p { margin: 5px 0; }
.hint { font-size: 12px; color: rgba(255, 255, 255, 0.25); }
.loading-state { text-align: center; padding: 40px; color: rgba(255, 255, 255, 0.4); }
</style>
