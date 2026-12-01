<template>
  <div class="chat-layout">
    <div class="chat-list-panel">
      <div class="chat-list-header">
        <h3>💬 Чаты</h3>
        <button class="new-chat-btn" @click="startNewChat">+</button>
      </div>
      <div class="chat-list">
        <div
          v-for="chat in chats"
          :key="chat.id"
          class="chat-item"
          :class="{ active: selectedChatId === chat.id }"
          @click="selectChat(chat.id)"
        >
          <div class="chat-avatar">{{ getChatAvatar(chat) }}</div>
          <div class="chat-preview">
            <div class="chat-name">{{ getChatDisplayName(chat) }}</div>
            <div class="chat-last-msg">{{ chat.last_message || 'Нет сообщений' }}</div>
          </div>
          <div class="chat-time" v-if="chat.last_message_time">{{ formatTime(chat.last_message_time) }}</div>
        </div>
        <div v-if="chats.length === 0" class="empty-chats">
          <p>Нет чатов</p>
          <p class="hint">Начните новый чат кнопкой +</p>
        </div>
      </div>
    </div>

    <div class="chat-window-panel">
      <div v-if="selectedChatId" class="chat-window">
        <div class="chat-header">
          <div class="chat-header-info">
            <div class="chat-header-avatar">{{ getChatAvatar(currentChat) }}</div>
            <div>
              <div class="chat-header-name">{{ getChatDisplayName(currentChat) }}</div>
              <div class="chat-header-status">Онлайн</div>
            </div>
          </div>
          <div class="encryption-badge" title="Сообщения зашифрованы E2E">
            🔒 E2E
          </div>
        </div>

        <div class="messages-area" ref="messagesContainer">
          <div
            v-for="msg in messages"
            :key="msg.id"
            class="message"
            :class="{ 'message-own': msg.sender_id === currentUserId }"
          >
            <div class="message-bubble">
              <div class="message-sender" v-if="currentChat.members && currentChat.members.length > 2">{{ msg.sender_username }}</div>
              <div class="message-text">{{ msg.decryptedContent || msg.content }}</div>
              <div class="message-time">{{ formatMessageTime(msg.timestamp) }}</div>
            </div>
          </div>
          <div v-if="loadingMessages" class="loading-msg">Загрузка...</div>
          <div v-if="decryptingMessages" class="loading-msg">Расшифровка...</div>
          <div v-if="messages.length === 0 && !loadingMessages" class="no-messages">
            <p>Нет сообщений</p>
            <p class="hint">Напишите первое сообщение!</p>
          </div>
        </div>

        <div class="message-input-area">
          <input
            v-model="newMessage"
            @keyup.enter="sendMessage"
            placeholder="Введите сообщение..."
            class="message-input"
            :disabled="!chatKeysReady"
          />
          <button class="send-btn" @click="sendMessage" :disabled="!chatKeysReady">➤</button>
        </div>
        <div v-if="!chatKeysReady" class="key-warning">
          Ожидание ключа шифрования...
        </div>
      </div>

      <div v-else class="chat-placeholder">
        <div class="placeholder-content">
          <div class="placeholder-icon">💬</div>
          <h2>NeonChat</h2>
          <p>Выберите чат или создайте новый</p>
          <p class="hint">🔒 Все сообщения защищены E2E шифрованием</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, watch, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import {
  encryptMessage,
  decryptMessage,
  getChatKey,
  setChatKey,
  hasChatKey,
  loadChatKeys,
  saveChatKeys
} from '../utils/encryption.js'

const route = useRoute()
const router = useRouter()
const messagesContainer = ref(null)

const chats = ref([])
const messages = ref([])
const newMessage = ref('')
const selectedChatId = ref(route.params.chatId ? parseInt(route.params.chatId) : null)
const loadingMessages = ref(false)
const decryptingMessages = ref(false)

const currentUserId = computed(() => parseInt(localStorage.getItem('user_id')) || null)

const currentChat = computed(() => {
  return chats.value.find(c => c.id === selectedChatId.value) || {}
})

const chatKeysReady = computed(() => {
  if (!selectedChatId.value) return true
  return hasChatKey(selectedChatId.value)
})

const getChatAvatar = (chat) => {
  if (chat.members && chat.members.length > 1) {
    return chat.name ? chat.name.charAt(0).toUpperCase() : 'G'
  }
  return chat.members && chat.members[0] ? chat.members[0].charAt(0).toUpperCase() : '?'
}

const getChatDisplayName = (chat) => {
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

const formatMessageTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
}

const fetchChats = async () => {
  try {
    const response = await axios.get('/chats/')
    chats.value = response.data
    for (const chat of chats.value) {
      if (!hasChatKey(chat.id)) {
        await fetchChatKey(chat.id)
      }
    }
  } catch (error) {
    console.error('Ошибка загрузки чатов:', error)
  }
}

const fetchChatKey = async (chatId) => {
  try {
    const response = await axios.get(`/chats/${chatId}/encryption-key`)
    if (response.data.encryption_key) {
      const key = await importKeyFromBase64(response.data.encryption_key)
      setChatKey(chatId, key)
    }
  } catch (error) {
    if (error.response?.status === 404) {
      console.log('Ключ шифрования не найден для чата', chatId)
    }
  }
}

const importKeyFromBase64 = async (keyBase64) => {
  const normalized = keyBase64
    .replace(/-/g, '+')
    .replace(/_/g, '/')
  const padding = normalized.length % 4
  const padded = padding === 0 ? normalized : normalized + '='.repeat(4 - padding)
  const keyBytes = Uint8Array.from(atob(padded), c => c.charCodeAt(0))
  return await crypto.subtle.importKey(
    'raw',
    keyBytes,
    { name: 'AES-GCM', length: 256 },
    true,
    ['encrypt', 'decrypt']
  )
}

const fetchMessages = async (chatId) => {
  loadingMessages.value = true
  decryptingMessages.value = true
  try {
    const response = await axios.get(`/chats/${chatId}/messages/`)
    const decryptedMessages = []
    for (const msg of response.data) {
      const decrypted = await decryptMessageContent(msg)
      decryptedMessages.push(decrypted)
    }
    messages.value = decryptedMessages
    nextTick(() => {
      scrollToBottom()
    })
  } catch (error) {
    console.error('Ошибка загрузки сообщений:', error)
  } finally {
    loadingMessages.value = false
    decryptingMessages.value = false
  }
}

const decryptMessageContent = async (msg) => {
  const key = getChatKey(msg.chat_id)
  if (!key) {
    return { ...msg, decryptedContent: '[Нет ключа]' }
  }
  try {
    const decrypted = await decryptMessage(msg.content, key)
    return { ...msg, decryptedContent: decrypted }
  } catch (error) {
    console.error('Ошибка расшифровки:', error)
    return { ...msg, decryptedContent: '[Ошибка расшифровки]' }
  }
}

const selectChat = (chatId) => {
  selectedChatId.value = chatId
  router.push(`/chats/${chatId}`)
  messages.value = []
  fetchMessages(chatId)
}

const sendMessage = async () => {
  if (!newMessage.value.trim() || !selectedChatId.value) return

  const key = getChatKey(selectedChatId.value)
  if (!key) {
    console.warn('Ключ шифрования не загружен. Попробуйте перезагрузить чат.')
    return
  }

  try {
    const encrypted = await encryptMessage(newMessage.value, key)
    const response = await axios.post(`/chats/${selectedChatId.value}/messages/`, {
      content: encrypted
    })
    const decrypted = await decryptMessage(encrypted, key)
    messages.value.push({ ...response.data, decryptedContent: decrypted })
    newMessage.value = ''
    nextTick(() => scrollToBottom())
  } catch (error) {
    console.error('Ошибка отправки:', error)
  }
}

const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const startNewChat = () => {
  router.push('/users')
}

const setupWebSocket = () => {
  const token = localStorage.getItem('access_token')
  if (!token) return

  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws-global`

  window.chatWs = new WebSocket(wsUrl, [`Bearer ${token}`])

  window.chatWs.onmessage = async (event) => {
    try {
      const data = JSON.parse(event.data)
      if (data.type === 'message_edited' || data.type === 'chat_updated') {
        if (data.chat_id === selectedChatId.value) {
          await fetchMessages(selectedChatId.value)
        }
      }
    } catch (e) {
      console.error('WS error:', e)
    }
  }

  window.chatWs.onclose = () => {
    setTimeout(setupWebSocket, 3000)
  }
}

onMounted(async () => {
  await loadChatKeys()
  await fetchChats()
  if (route.params.chatId) {
    selectChat(parseInt(route.params.chatId))
  }
  setupWebSocket()
})

onUnmounted(() => {
  if (window.chatWs) {
    window.chatWs.close()
  }
})

watch(() => route.params.chatId, (newId) => {
  if (newId) {
    selectChat(parseInt(newId))
  }
})
</script>

<style scoped>
.chat-layout {
  display: flex;
  height: calc(100vh - 0px);
  margin-left: 0;
}

.chat-list-panel {
  width: 320px;
  background: rgba(15, 0, 25, 0.95);
  border-right: 2px solid rgba(255, 0, 222, 0.3);
  display: flex;
  flex-direction: column;
}

.chat-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid rgba(255, 0, 222, 0.3);
}

.chat-list-header h3 {
  color: #ffd700;
  margin: 0;
  font-size: 20px;
  text-shadow: 0 0 10px rgba(255, 215, 0, 0.5);
}

.new-chat-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  border: none;
  color: #000;
  font-size: 24px;
  font-weight: bold;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
}

.new-chat-btn:hover {
  transform: scale(1.1);
  box-shadow: 0 0 20px #ff00de;
}

.chat-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.chat-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 15px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 5px;
}

.chat-item:hover {
  background: rgba(255, 0, 222, 0.15);
}

.chat-item.active {
  background: linear-gradient(135deg, rgba(255, 0, 222, 0.3), rgba(255, 215, 0, 0.2));
  border: 1px solid #ff00de;
  box-shadow: 0 0 15px rgba(255, 0, 222, 0.3);
}

.chat-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: bold;
  color: #000;
  flex-shrink: 0;
  box-shadow: 0 0 10px rgba(255, 0, 222, 0.4);
}

.chat-preview {
  flex: 1;
  overflow: hidden;
}

.chat-name {
  color: #fff;
  font-weight: bold;
  font-size: 15px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chat-last-msg {
  color: rgba(255, 255, 255, 0.5);
  font-size: 13px;
  margin-top: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chat-time {
  color: rgba(255, 255, 255, 0.4);
  font-size: 12px;
  flex-shrink: 0;
}

.empty-chats {
  text-align: center;
  padding: 40px 20px;
  color: rgba(255, 255, 255, 0.5);
}

.empty-chats .hint {
  font-size: 13px;
  margin-top: 8px;
}

.chat-window-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: rgba(10, 0, 20, 0.98);
}

.chat-window {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.chat-header {
  padding: 20px;
  background: rgba(20, 0, 30, 0.9);
  border-bottom: 2px solid rgba(255, 0, 222, 0.3);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chat-header-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.chat-header-avatar {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ffd700, #ff00de);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
  color: #000;
}

.chat-header-name {
  color: #fff;
  font-weight: bold;
  font-size: 17px;
}

.chat-header-status {
  color: #00ff88;
  font-size: 13px;
  margin-top: 2px;
}

.encryption-badge {
  background: rgba(0, 255, 136, 0.2);
  border: 1px solid #00ff88;
  color: #00ff88;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.messages-area {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.message {
  display: flex;
}

.message-own {
  justify-content: flex-end;
}

.message-bubble {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 16px;
  position: relative;
}

.message:not(.message-own) .message-bubble {
  background: rgba(255, 0, 222, 0.15);
  border: 1px solid rgba(255, 0, 222, 0.3);
  border-top-left-radius: 4px;
}

.message-own .message-bubble {
  background: rgba(255, 215, 0, 0.2);
  border: 1px solid rgba(255, 215, 0, 0.4);
  border-top-right-radius: 4px;
}

.message-sender {
  color: #ffd700;
  font-size: 12px;
  font-weight: bold;
  margin-bottom: 4px;
}

.message-text {
  color: #fff;
  font-size: 15px;
  line-height: 1.4;
  word-wrap: break-word;
}

.message-time {
  color: rgba(255, 255, 255, 0.4);
  font-size: 11px;
  margin-top: 5px;
  text-align: right;
}

.loading-msg {
  text-align: center;
  color: rgba(255, 255, 255, 0.4);
  padding: 20px;
}

.no-messages {
  text-align: center;
  padding: 60px 20px;
  color: rgba(255, 255, 255, 0.4);
}

.no-messages .hint {
  font-size: 14px;
  margin-top: 10px;
}

.message-input-area {
  display: flex;
  gap: 10px;
  padding: 20px;
  background: rgba(20, 0, 30, 0.9);
  border-top: 1px solid rgba(255, 0, 222, 0.3);
}

.message-input {
  flex: 1;
  padding: 14px 18px;
  background: rgba(0, 0, 0, 0.5);
  border: 2px solid rgba(255, 0, 222, 0.5);
  border-radius: 25px;
  color: #fff;
  font-size: 15px;
  outline: none;
  transition: all 0.3s ease;
}

.message-input:focus {
  border-color: #ffd700;
  box-shadow: 0 0 15px rgba(255, 215, 0, 0.3);
}

.message-input::placeholder {
  color: rgba(255, 255, 255, 0.3);
}

.message-input:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.send-btn {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  border: none;
  color: #000;
  font-size: 20px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
}

.send-btn:hover:not(:disabled) {
  transform: scale(1.1);
  box-shadow: 0 0 20px #ff00de;
}

.send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.key-warning {
  background: rgba(255, 165, 0, 0.2);
  border: 1px solid #ffa500;
  color: #ffa500;
  padding: 8px 20px;
  text-align: center;
  font-size: 13px;
}

.chat-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.placeholder-content {
  text-align: center;
  color: rgba(255, 255, 255, 0.5);
}

.placeholder-icon {
  font-size: 80px;
  margin-bottom: 20px;
}

.placeholder-content h2 {
  color: #ffd700;
  text-shadow: 0 0 20px rgba(255, 215, 0, 0.5);
  margin-bottom: 10px;
}

.placeholder-content .hint {
  color: #00ff88;
  font-size: 14px;
  margin-top: 15px;
}
</style>
