<template>
  <div class="chat-view">
    <!-- Средняя колонка -->
    <ChatListPanel
      v-if="activeTab === 'chats'"
      :chats="chats"
      :selected-chat-id="selectedChatId"
      :loading="loadingChats"
      @select-chat="selectChat"
    />
    <UsersPanel
      v-else-if="activeTab === 'users'"
      :users="users"
      :loading="loadingUsers"
      @select-user="startChatWithUser"
    />
    <SessionsPanel
      v-else-if="activeTab === 'sessions'"
      :sessions="sessions"
      :loading="loadingSessions"
      @revoke="revokeSession"
      @load="fetchSessions"
    />

    <!-- Правая колонка: открытый чат -->
    <div class="chat-window-panel">
      <div v-if="selectedChatId" class="chat-window">
        <!-- Header -->
        <div class="chat-header">
          <div class="chat-header-info">
            <div class="chat-header-avatar">{{ currentChatAvatar }}</div>
            <div>
              <div class="chat-header-name">{{ currentChatName }}</div>
              <div class="chat-header-encrypted">🔒 Зашифровано</div>
            </div>
          </div>
        </div>

        <!-- Сообщения -->
        <div class="messages-area" ref="messagesContainer">
          <div class="messages-spacer"></div>
          <div
            v-for="msg in messages"
            :key="msg.id"
            :data-msg-id="msg.id"
            class="message"
            :class="{
              'message-own': msg.sender_id === currentUserId,
              'message-select-mode': selectionMode,
              'message-selected': selectedMessageIds.includes(msg.id)
            }"
            @click="handleMessageClick(msg)"
            @contextmenu.prevent="showContextMenu($event, msg)"
          >
            <div class="message-select-checkbox" v-if="selectionMode">
              <input
                type="checkbox"
                :checked="selectedMessageIds.includes(msg.id)"
                @click.stop="toggleMessageSelection(msg.id)"
              />
            </div>
            <div class="message-bubble">
              <!-- Пересланное -->
              <div class="forwarded-label" v-if="msg.forwarded_from_username">
                ↪ Переслано от {{ msg.forwarded_from_username }}
              </div>
              <!-- Ответ -->
              <div class="reply-preview" v-if="msg.reply_to" @click="scrollToMessage(msg.reply_to.id)">
                <div class="reply-author">{{ msg.reply_to.sender_username }}</div>
                <div class="reply-text">{{ msg.reply_to.content }}</div>
              </div>
              <div class="message-sender" v-if="currentChatMembers > 2">{{ msg.sender_username }}</div>
              <div class="message-text">{{ msg.content }}</div>
              <!-- Файлы -->
              <div v-if="msg.files && msg.files.length > 0" class="message-files">
                <div v-for="file in msg.files" :key="file.id" class="file-attachment" @click="openImagePreview(file)">
                  <button v-if="file.sender_id === currentUserId" class="file-delete-btn" title="Удалить файл" @click.stop="deleteFile(file, $event)">&times;</button>
                  <img v-if="file.file_type?.startsWith('image/')" :src="'/files/' + file.id + '/download'" class="file-thumbnail" :alt="file.filename" />
                  <video v-else-if="file.file_type?.startsWith('video/')" :src="'/files/' + file.id + '/download'" class="file-thumbnail-video" :alt="file.filename" />
                  <span v-else class="file-icon">{{ getFileIcon(file.file_type) }}</span>
                  <div class="file-info">
                    <span class="file-name">{{ file.filename }}</span>
                    <span class="file-size">{{ formatFileSize(file.file_size) }}</span>
                  </div>
                </div>
              </div>
              <div class="message-meta">
                <span class="edited-label" v-if="msg.is_edited">ред.</span>
                <span class="message-time">{{ formatMsgTime(msg.timestamp) }}</span>
                <span v-if="msg.sender_id === currentUserId" class="message-status">
                  <span v-if="msg.is_read" class="read-check">✓✓</span>
                  <span v-else class="unread-check">✓</span>
                </span>
              </div>
            </div>
          </div>

          <div v-if="loadingMessages" class="loading-msg">Загрузка...</div>
          <div v-if="messages.length === 0 && !loadingMessages" class="no-messages">
            <p>Нет сообщений</p>
            <p class="hint">Напишите первое сообщение!</p>
          </div>
        </div>

        <!-- Контекстное меню -->
        <div
          v-if="contextMenu.show"
          class="context-menu"
          :style="{ top: contextMenu.y + 'px', left: contextMenu.x + 'px' }"
        >
          <div class="context-item" @click="replyToMessage(contextMenu.msg)">↩ Ответить</div>
          <div class="context-item" v-if="contextMenu.msg?.sender_id === currentUserId" @click="startEditMessage(contextMenu.msg)">✏️ Редактировать</div>
          <div class="context-item" @click="startForwardMessage(contextMenu.msg)">↪ Переслать</div>
          <div class="context-item" @click="enableSelectionMode(contextMenu.msg)">☑ Выбрать несколько</div>
          <div class="context-item delete-item" v-if="contextMenu.msg?.sender_id === currentUserId" @click="deleteMessage(contextMenu.msg)">🗑️ Удалить</div>
        </div>

        <!-- Модалка пересылки -->
        <div v-if="forwardModal.show" class="modal-overlay" @click.self="forwardModal.show = false">
          <div class="forward-modal">
            <h3>Переслать в чат</h3>
            <div class="forward-chat-list">
              <div
                v-for="c in chats.filter(ch => ch.id !== selectedChatId)"
                :key="c.id"
                class="forward-chat-item"
                @click="doForward(c.id)"
              >
                <div class="forward-chat-avatar">{{ getAvatar(c) }}</div>
                <span>{{ getName(c) }}</span>
              </div>
            </div>
            <button class="forward-cancel" @click="forwardModal.show = false">Отмена</button>
          </div>
        </div>

        <!-- Модалка просмотра изображения/видео -->
        <div v-if="imagePreview.show" class="modal-overlay" @click.self="closeImagePreview">
          <div class="image-preview-modal">
            <button class="image-preview-close" @click="closeImagePreview">&times;</button>
            <video v-if="imagePreview.file?.file_type?.startsWith('video/')" :src="imagePreview.url" controls class="video-preview-player" />
            <img v-else-if="imagePreview.file?.file_type?.startsWith('image/')" :src="imagePreview.url" :alt="imagePreview.file?.filename" class="image-preview-img" />
            <audio v-else-if="imagePreview.file?.file_type?.startsWith('audio/')" :src="imagePreview.url" controls class="audio-preview-player" />
            <div v-else class="file-preview-generic">
              <span class="file-icon-large">{{ getFileIcon(imagePreview.file?.file_type) }}</span>
            </div>
            <div class="image-preview-info">
              <span class="image-preview-filename">{{ imagePreview.file?.filename }}</span>
              <span class="image-preview-size">{{ formatFileSize(imagePreview.file?.file_size) }}</span>
              <button class="image-preview-download" @click="downloadFile(imagePreview.file)">Скачать</button>
              <button v-if="imagePreview.file?.sender_id === currentUserId" class="image-preview-delete" @click="deleteFile(imagePreview.file)">Удалить</button>
            </div>
          </div>
        </div>

        <div v-if="selectionMode" class="selection-toolbar">
          <div class="selection-info">Выбрано: {{ selectedMessageIds.length }}</div>
          <div class="selection-actions">
            <button class="selection-btn" :disabled="selectedMessageIds.length === 0" @click="openBulkForward">↪ Переслать</button>
            <button class="selection-btn delete" :disabled="selectedOwnMessageIds.length === 0" @click="deleteSelectedMessages">🗑️ Удалить</button>
            <button class="selection-btn ghost" @click="clearSelection">Отмена</button>
          </div>
        </div>

        <!-- Баннер ответа / редактирования -->
        <div v-if="replyTo || editingMessage" class="action-banner">
          <div class="action-banner-info">
            <span class="action-banner-label" v-if="editingMessage">✏️ Редактирование</span>
            <span class="action-banner-label" v-else>↩ Ответ для {{ replyTo?.sender_username }}</span>
            <span class="action-banner-text">{{ editingMessage ? editingMessage.content : replyTo?.content }}</span>
          </div>
          <button class="action-banner-close" @click="cancelAction">✕</button>
        </div>

        <!-- Ввод -->
        <div class="message-input-area" @click.stop>
          <div v-if="showEmojiPicker" class="emoji-picker" @click.stop>
            <div class="emoji-grid">
              <span v-for="emoji in emojis" :key="emoji" class="emoji-item" @click.stop="insertEmoji(emoji)">{{ emoji }}</span>
            </div>
          </div>
          <button class="emoji-toggle-btn" type="button" @click.stop="toggleEmojiPicker">😊</button>
          <button class="file-toggle-btn" type="button" @click.stop="toggleFileUploader">📎</button>
          <div class="input-wrapper">
            <textarea
              v-model="newMessage"
              @keydown.enter.exact.prevent="handleSend"
              :placeholder="editingMessage ? 'Редактировать сообщение...' : 'Написать сообщение...'"
              class="message-input"
              :maxlength="4000"
              rows="1"
              @input="autoResize"
              ref="messageInput"
            ></textarea>
            <span class="char-counter" :class="{ 'char-warning': newMessage.length > 3800 }">{{ newMessage.length }}/4000</span>
          </div>
          <button class="send-btn" type="button" @click="handleSend">{{ editingMessage ? '✓' : '➤' }}</button>
        </div>

        <FileUploader
          v-if="showFileUploader"
          :chat-id="selectedChatId"
          :show-uploader="showFileUploader"
          @files-uploaded="handleFilesUploaded"
          @close="showFileUploader = false"
        />
      </div>

      <!-- Заглушка -->
      <div v-else class="chat-placeholder">
        <div class="placeholder-content">
          <div class="placeholder-icon">💬</div>
          <h2>NeonChat</h2>
          <p>Выберите чат или пользователя</p>
        </div>
      </div>
    </div>

    <ProfileModal v-if="showProfile" @close="showProfile = false" />

    <ConfirmationModal
      :show="confirmModal.show"
      :title="confirmModal.title"
      :message="confirmModal.message"
      :type="confirmModal.type"
      :confirm-text="confirmModal.confirmText"
      :cancel-text="confirmModal.cancelText"
      @confirm="handleConfirm"
      @cancel="handleCancel"
    />
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import axios from 'axios'
import ChatListPanel from './ChatListPanel.vue'
import UsersPanel from './UsersPanel.vue'
import SessionsPanel from './SessionsPanel.vue'
import ProfileModal from './ProfileModal.vue'
import FileUploader from './FileUploader.vue'
import ConfirmationModal from './ConfirmationModal.vue'

import { ref, computed, nextTick, onMounted, onUnmounted, watch } from 'vue'
import {
  generateChatKey,
  exportKey,
  importKey,
  encryptMessage,
  decryptMessage,
  setChatKey,
  getChatKey,
  hasChatKey,
  loadChatKeys,
  saveChatKeys
} from '../utils/encryption.js'

const router = useRouter()

const props = defineProps({
  tab: { type: String, default: 'chats' }
})

const activeTab = computed(() => props.tab)
const chats = ref([])
const users = ref([])
const sessions = ref([])
const messages = ref([])
const newMessage = ref('')
const selectedChatId = ref(null)
const showProfile = ref(false)

const loadingChats = ref(false)
const loadingUsers = ref(false)
const loadingMessages = ref(false)
const loadingSessions = ref(false)

const ws = ref(null)
const wsGlobal = ref(null)
const wsGlobalRetryDelay = ref(1000)
const wsGlobalMaxRetryDelay = 30000
const messageInput = ref(null)

// Reply / Edit / Forward state
const replyTo = ref(null)
const editingMessage = ref(null)
const forwardModal = ref({ show: false, msg: null })
const imagePreview = ref({ show: false, file: null, url: null })
const contextMenu = ref({ show: false, x: 0, y: 0, msg: null })
const showEmojiPicker = ref(false)
const showFileUploader = ref(false)
const selectionMode = ref(false)
const selectedMessageIds = ref([])

const confirmModal = ref({ show: false, title: '', message: '', type: 'alert', confirmText: 'OK', cancelText: null, resolve: null })

function showAlert(title, message) {
  confirmModal.value = { show: true, title, message, type: 'alert', confirmText: 'OK', cancelText: null, resolve: null }
}

function showConfirm(title, message) {
  return new Promise(resolve => {
    confirmModal.value = { show: true, title, message, type: 'confirm', confirmText: 'Да', cancelText: 'Отмена', resolve }
  })
}

function handleConfirm() {
  if (confirmModal.value.resolve) {
    confirmModal.value.resolve(true)
  }
  confirmModal.value.show = false
}

function handleCancel() {
  if (confirmModal.value.resolve) {
    confirmModal.value.resolve(false)
  }
  confirmModal.value.show = false
}

const emojis = [
  '😀','😂','😍','🥰','😎','🤔','😢','😡','🥳','🤩',
  '😴','🤗','😱','🤮','💀','👻','🔥','❤️','💔','👍',
  '👎','👋','🙏','💪','🎉','🎊','✨','⭐','🌈','🌟',
  '💬','📎','📷','🎵','🎮','🏆','💡','🔒','🚀','💎',
  '🍕','🍔','☕','🍺','🎂','🌹','🐱','🐶','😈','👀'
]

const currentUserId = computed(() => parseInt(localStorage.getItem('user_id')) || null)
const currentUsername = computed(() => localStorage.getItem('username') || '')
const currentChat = computed(() => chats.value.find(c => c.id === selectedChatId.value))
const currentChatAvatar = computed(() => {
  const c = currentChat.value
  if (!c) return '?'
  if (c.name) return c.name.charAt(0).toUpperCase()
  if (c.members && c.members.length === 1) return c.members[0].charAt(0).toUpperCase()
  return 'G'
})
const currentChatName = computed(() => {
  const c = currentChat.value
  if (!c) return ''
  if (c.name) return c.name
  if (c.members && c.members.length === 1) return c.members[0]
  if (c.members) return c.members.join(', ')
  return 'Чат'
})
const currentChatMembers = computed(() => currentChat.value?.members?.length || 0)
const selectedOwnMessageIds = computed(() =>
  selectedMessageIds.value.filter(id => {
    const msg = messages.value.find(message => message.id === id)
    return msg?.sender_id === currentUserId.value
  })
)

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

// === Fetch ===
const fetchChats = async () => {
  loadingChats.value = true
  try { 
    const res = await axios.get('/chats/')
    chats.value = res.data
    // Загружаем ключи для всех чатов одним запросом
    const chatIds = res.data.map(c => c.id)
    if (chatIds.length > 0) {
      try {
        const keysRes = await axios.get('/chats/encryption-keys/batch', {
          params: { chat_ids: chatIds.join(',') }
        })
        for (const chatIdStr in keysRes.data) {
          const chatId = parseInt(chatIdStr)
          if (!hasChatKey(chatId) && keysRes.data[chatIdStr]) {
            const key = await importKey(keysRes.data[chatIdStr])
            setChatKey(chatId, key)
          }
        }
        await saveChatKeys()
      } catch (e) {
        console.warn('Не удалось загрузить ключи пачкой, загружаем по одному:', e)
        for (const chat of res.data) {
          await initEncryptionKey(chat.id)
        }
      }
    }
  }
  catch (e) { console.error('Ошибка чатов:', e) }
  finally { loadingChats.value = false }
}

const fetchUsers = async () => {
  loadingUsers.value = true
  try { const res = await axios.get('/users/'); users.value = res.data }
  catch (e) { console.error('Ошибка пользователей:', e) }
  finally { loadingUsers.value = false }
}

const fetchSessions = async () => {
  loadingSessions.value = true
  try { const res = await axios.get('/sessions/'); sessions.value = res.data }
  catch (e) { console.error('Ошибка сессий:', e) }
  finally { loadingSessions.value = false }
}

const fetchMessages = async (chatId) => {
  loadingMessages.value = true
  try {
    const res = await axios.get(`/chats/${chatId}/messages/`)
    // Расшифровываем все сообщения
    const key = getChatKey(chatId)
    if (key) {
      const decryptedMessages = await Promise.all(
        res.data.map(async (msg) => {
          const decryptedContent = await decryptMessage(msg.content, key)
          return { ...msg, content: decryptedContent }
        })
      )
      messages.value = decryptedMessages
    } else {
      messages.value = res.data
    }
    scrollToBottom()
    markAllAsRead(chatId)
  } catch (e) { console.error('Ошибка сообщений:', e) }
  finally { loadingMessages.value = false }
}

const markAllAsRead = async (chatId) => {
  try {
    await axios.put(`/chats/${chatId}/messages/read-all`)
    const chat = chats.value.find(c => c.id === chatId)
    if (chat) chat.unread_count = 0
  } catch (e) { console.error('Ошибка mark-read:', e) }
}

// === Local chat update helper ===
const updateChatInList = (chatId, updates) => {
  const idx = chats.value.findIndex(c => c.id === chatId)
  if (idx !== -1) {
    chats.value[idx] = { ...chats.value[idx], ...updates }
    // Перемещаем чат в начало списка
    const chat = chats.value.splice(idx, 1)[0]
    chats.value.unshift(chat)
  }
}

// === Actions ===
const selectChat = async (chatId) => {
  disconnectWebSocket()
  selectedChatId.value = chatId
  messages.value = []
  clearSelection()
  cancelAction()
  
  // Загружаем или создаём ключ шифрования
  await initEncryptionKey(chatId)
  
  fetchMessages(chatId)
  connectWebSocket(chatId)
}

const createAndStoreChatKey = async (chatId) => {
  const newKey = await generateChatKey()
  const newKeyBase64 = await exportKey(newKey)

  setChatKey(chatId, newKey)
  await saveChatKeys()
  try {
    await axios.post(`/chats/${chatId}/encryption-key`, {
      encryption_key: newKeyBase64
    })
  } catch (error) {
    if (error.response?.status === 409) {
      console.log('[E2E] Ключ уже установлен, загружаем с сервера')
      const res = await axios.get(`/chats/${chatId}/encryption-key`)
      if (res.data.encryption_key) {
        const serverKey = await importKey(res.data.encryption_key)
        setChatKey(chatId, serverKey)
        await saveChatKeys()
        return serverKey
      }
    }
    throw error
  }

  return newKey
}

const initEncryptionKey = async (chatId) => {
  // Если ключ уже есть, используем его
  if (hasChatKey(chatId)) {
    console.log('[E2E] Ключ для чата', chatId, 'уже есть')
    return getChatKey(chatId)
  }

  try {
    const res = await axios.get(`/chats/${chatId}/encryption-key`)
    const keyBase64 = res.data.encryption_key

    if (keyBase64) {
      const key = await importKey(keyBase64)
      setChatKey(chatId, key)
      await saveChatKeys()
      console.log('[E2E] Ключ для чата', chatId, 'загружен с сервера')
      return key
    }

    const key = await createAndStoreChatKey(chatId)
    console.log('[E2E] Новый ключ для чата', chatId, 'создан и отправлен')
    return key
  } catch (e) {
    console.error('[E2E] Ошибка инициализации ключа:', e)
    return null
  }
}

const startChatWithUser = async (user) => {
  try {
    const chatsRes = await axios.get('/chats/')
    const existing = chatsRes.data.find(c => c.members && c.members.length === 2 && c.members.some(m => m.toLowerCase() === user.username.toLowerCase()))
    if (existing) { selectChat(existing.id); return }
    const createRes = await axios.post('/chats/', { name: null, user_ids: [user.id] })
    await fetchChats()
    
    // Инициализируем ключ для нового чата
    await initEncryptionKey(createRes.data.id)
    
    selectChat(createRes.data.id)
  } catch (e) { console.error('Ошибка создания чата:', e) }
}

const handleSend = () => {
  if (editingMessage.value) { saveEdit() } else { sendMessage() }
}

const sendMessage = async () => {
  if (!newMessage.value.trim() || !selectedChatId.value) return
  if (newMessage.value.length > 4000) {
    showAlert('Ошибка', 'Сообщение слишком длинное (максимум 4000 символов)')
    return
  }
  showEmojiPicker.value = false
  
  try {
    // Шифруем сообщение перед отправкой
    const key = getChatKey(selectedChatId.value)
    let encryptedContent = newMessage.value
    
    if (key) {
      encryptedContent = await encryptMessage(newMessage.value, key)
    } else {
      console.error('[E2E] Нет ключа для чата', selectedChatId.value)
      return
    }
    
    const res = await axios.post(`/chats/${selectedChatId.value}/messages/`, {
      content: encryptedContent,
      reply_to_id: replyTo.value?.id || null
    })
    
    const originalText = newMessage.value
    const decryptedMsg = {
      ...res.data,
      content: originalText
    }
    
    const exists = messages.value.some(msg => msg.id === res.data.id)
    if (!exists) { messages.value.push(decryptedMsg); scrollToBottom() }
    newMessage.value = ''
    replyTo.value = null
    if (messageInput.value) messageInput.value.style.height = 'auto'
    updateChatInList(selectedChatId.value, {
      last_message: originalText.substring(0, 50) + (originalText.length > 50 ? '...' : ''),
      last_message_time: res.data.timestamp
    })
  } catch (e) { console.error('Ошибка отправки:', e) }
}

const saveEdit = async () => {
  if (!newMessage.value.trim() || !editingMessage.value) return
  try {
    // Шифруем отредактированное сообщение
    const key = getChatKey(selectedChatId.value)
    let encryptedContent = newMessage.value
    
    if (key) {
      encryptedContent = await encryptMessage(newMessage.value, key)
    }
    
    const res = await axios.put(
      `/chats/${selectedChatId.value}/messages/${editingMessage.value.id}`,
      { content: encryptedContent }
    )
    
    // Обновляем с расшифрованным содержимым
    const idx = messages.value.findIndex(m => m.id === res.data.id)
    if (idx !== -1) {
      messages.value[idx] = {
        ...res.data,
        content: newMessage.value
      }
    }
    cancelAction()
  } catch (e) { console.error('Ошибка редактирования:', e) }
}

// === Context menu ===
const showContextMenu = (event, msg) => {
  const itemsCount = 3 + (msg?.sender_id === currentUserId.value ? 2 : 0)
  const menuWidth = 190
  const menuHeight = itemsCount * 44 + 12
  const windowWidth = window.innerWidth
  const windowHeight = window.innerHeight

  let x = event.clientX
  let y = event.clientY

  if (x + menuWidth > windowWidth) {
    x = windowWidth - menuWidth - 12
  }

  if (y + menuHeight > windowHeight) {
    y = windowHeight - menuHeight - 12
  }

  x = Math.max(12, x)
  y = Math.max(12, y)

  contextMenu.value = { show: true, x, y, msg }
}
const closeContextMenu = () => { contextMenu.value.show = false }

const replyToMessage = (msg) => {
  replyTo.value = msg
  editingMessage.value = null
  closeContextMenu()
  nextTick(() => messageInput.value?.focus())
}

const startEditMessage = (msg) => {
  editingMessage.value = msg
  newMessage.value = msg.content
  replyTo.value = null
  closeContextMenu()
  nextTick(() => messageInput.value?.focus())
}

const startForwardMessage = (msg) => {
  forwardModal.value = { show: true, msg, bulk: false }
  closeContextMenu()
}

const openBulkForward = () => {
  if (!selectedMessageIds.value.length) return
  forwardModal.value = { show: true, msg: null, bulk: true }
}

const doForward = async (targetChatId) => {
  try {
    if (forwardModal.value.bulk) {
      for (const messageId of selectedMessageIds.value) {
        await axios.post(
          `/chats/${selectedChatId.value}/messages/${messageId}/forward`,
          { target_chat_id: targetChatId }
        )
      }
      clearSelection()
    } else {
      if (!forwardModal.value.msg) return
      await axios.post(
        `/chats/${selectedChatId.value}/messages/${forwardModal.value.msg.id}/forward`,
        { target_chat_id: targetChatId }
      )
    }

    forwardModal.value = { show: false, msg: null, bulk: false }
  } catch (e) { console.error('Ошибка пересылки:', e) }
}

const deleteMessage = async (msg) => {
  closeContextMenu()
  if (!msg || msg.sender_id !== currentUserId.value) return
  
  if (!await showConfirm('Подтверждение', 'Вы уверены, что хотите удалить это сообщение?')) {
    return
  }
  
  try {
    await axios.delete(`/chats/${selectedChatId.value}/messages/${msg.id}`)
    const idx = messages.value.findIndex(m => m.id === msg.id)
    if (idx !== -1) {
      messages.value.splice(idx, 1)
    }
  } catch (e) { 
    console.error('Ошибка удаления:', e)
    showAlert('Ошибка', 'Не удалось удалить сообщение')
  }
}

const clearSelection = () => {
  selectionMode.value = false
  selectedMessageIds.value = []
}

const toggleMessageSelection = (messageId) => {
  if (selectedMessageIds.value.includes(messageId)) {
    selectedMessageIds.value = selectedMessageIds.value.filter(id => id !== messageId)
  } else {
    selectedMessageIds.value = [...selectedMessageIds.value, messageId]
  }
}

const enableSelectionMode = (msg = null) => {
  selectionMode.value = true
  closeContextMenu()
  if (msg) toggleMessageSelection(msg.id)
}

const handleMessageClick = (msg) => {
  if (!selectionMode.value) return
  toggleMessageSelection(msg.id)
}

const deleteSelectedMessages = async () => {
  if (!selectedOwnMessageIds.value.length) return
  if (!await showConfirm('Подтверждение', `Удалить выбранные сообщения (${selectedOwnMessageIds.value.length})?`)) return

  try {
    for (const messageId of selectedOwnMessageIds.value) {
      await axios.delete(`/chats/${selectedChatId.value}/messages/${messageId}`)
    }
    messages.value = messages.value.filter(msg => !selectedOwnMessageIds.value.includes(msg.id))
    clearSelection()
  } catch (e) {
    console.error('Ошибка массового удаления:', e)
    showAlert('Ошибка', 'Не удалось удалить выбранные сообщения')
  }
}

const toggleEmojiPicker = () => {
  contextMenu.value.show = false
  showEmojiPicker.value = !showEmojiPicker.value
  showFileUploader.value = false
  if (showEmojiPicker.value) {
    nextTick(() => messageInput.value?.focus())
  }
}

const toggleFileUploader = () => {
  contextMenu.value.show = false
  showFileUploader.value = !showFileUploader.value
  showEmojiPicker.value = false
}

const handleFilesUploaded = async (fileIds) => {
  if (!selectedChatId.value || fileIds.length === 0) return

  const key = getChatKey(selectedChatId.value)
  if (!key) {
    showAlert('Ошибка', 'Нет ключа шифрования для этого чата')
    return
  }

  const content = `[Файлы: ${fileIds.length}]`
  const encryptedContent = await encryptMessage(content, key)

  const res = await axios.post(`/chats/${selectedChatId.value}/messages/`, {
    content: encryptedContent,
    reply_to_id: replyTo.value?.id || null,
    file_ids: fileIds
  })

  const newMsg = { ...res.data, content }
  const exists = messages.value.some(msg => msg.id === newMsg.id)
  if (!exists) { messages.value.push(newMsg); scrollToBottom() }
}

const cancelAction = () => {
  replyTo.value = null
  editingMessage.value = null
  newMessage.value = ''
  showEmojiPicker.value = false
}

const downloadFile = async (file) => {
  try {
    const response = await axios.get(`/${file.id}/download`, {
      responseType: 'blob'
    })

    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', file.filename)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (error) {
    console.error('Download error:', error)
    showAlert('Ошибка', 'Ошибка скачивания файла')
  }
}

const openImagePreview = async (file) => {
  const type = file.file_type || ''
  if (!type.startsWith('image/') && !type.startsWith('video/') && !type.startsWith('audio/')) {
    downloadFile(file)
    return
  }
  try {
    const response = await axios.get(`/${file.id}/download`, {
      responseType: 'blob'
    })
    const url = window.URL.createObjectURL(new Blob([response.data], { type }))
    imagePreview.value = { show: true, file, url }
  } catch (error) {
    console.error('Preview error:', error)
    showAlert('Ошибка', 'Ошибка загрузки файла')
  }
}

const closeImagePreview = () => {
  if (imagePreview.value.url) {
    window.URL.revokeObjectURL(imagePreview.value.url)
  }
  imagePreview.value = { show: false, file: null, url: null }
}

const deleteFile = async (file, event) => {
  if (!await showConfirm('Подтверждение', 'Удалить этот файл?')) return
  try {
    await axios.delete(`/${file.id}`)
    for (const msg of messages.value) {
      if (msg.files) {
        msg.files = msg.files.filter(f => f.id !== file.id)
      }
    }
    closeImagePreview()
  } catch (e) {
    console.error('File delete error:', e)
    showAlert('Ошибка', 'Не удалось удалить файл')
  }
}

const getFileIcon = (mimeType) => {
  if (!mimeType) return '📄'
  if (mimeType.startsWith('image/')) return '📷'
  if (mimeType.startsWith('video/')) return '🎬'
  if (mimeType.startsWith('audio/')) return '🎵'
  if (mimeType.includes('pdf')) return '📕'
  if (mimeType.includes('word') || mimeType.includes('document')) return '📝'
  if (mimeType.includes('excel') || mimeType.includes('spreadsheet')) return '📊'
  if (mimeType.includes('zip') || mimeType.includes('rar') || mimeType.includes('7z')) return '📦'
  return '📄'
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

const insertEmoji = (emoji) => {
  if (newMessage.value.length + emoji.length <= 4000) {
    newMessage.value += emoji
    nextTick(() => {
      messageInput.value?.focus()
      if (messageInput.value) {
        messageInput.value.style.height = 'auto'
        messageInput.value.style.height = Math.min(messageInput.value.scrollHeight, 120) + 'px'
      }
    })
  }
}

const scrollToMessage = (msgId) => {
  // Try to find in current messages
  let el = document.querySelector(`[data-msg-id="${msgId}"]`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    el.classList.add('message-highlight')
    setTimeout(() => el.classList.remove('message-highlight'), 2000)
    return
  }
  
  // If not found, might need to load more messages
  console.log('Message not found in current view:', msgId)
}

const autoResize = (e) => {
  const el = e.target
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 120) + 'px'
}

const revokeSession = async (sessionId) => {
  try { await axios.delete(`/sessions/${sessionId}`); await fetchSessions() }
  catch (e) { console.error('Ошибка:', e) }
}

// === WebSocket (chat) ===
const connectWebSocket = (chatId) => {
  const token = localStorage.getItem('access_token')
  if (!token) return
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws/${chatId}`
  ws.value = new WebSocket(wsUrl, [`Bearer ${token}`])
  ws.value.onopen = () => console.log('✅ WS подключён к чату', chatId)
  ws.value.onmessage = async (event) => {
    const data = JSON.parse(event.data)

    // Обработка обновления ключа шифрования
    if (data.type === 'encryption_key_updated') {
      const key = await importKey(data.encryption_key)
      setChatKey(data.chat_id, key)
      await saveChatKeys()
      console.log('[E2E] Ключ для чата', data.chat_id, 'обновлён через WS')
      return
    }

    if (data.type === 'messages_read') {
      messages.value.forEach(msg => { if (msg.sender_id === currentUserId.value) msg.is_read = true })
      return
    }

    if (data.type === 'message_edited') {
      const idx = messages.value.findIndex(m => m.id === data.id)
      if (idx !== -1) {
        const { type, ...msgData } = data
        // Расшифровываем отредактированное сообщение
        const key = getChatKey(chatId)
        if (key) {
          msgData.content = await decryptMessage(msgData.content, key)
        }
        messages.value[idx] = msgData
      }
      return
    }

    // Обработка удаления сообщения
    if (data.type === 'message_deleted') {
      const idx = messages.value.findIndex(m => m.id === data.message_id)
      if (idx !== -1) {
        messages.value.splice(idx, 1)
      }
      return
    }

    // Обычное сообщение - расшифровываем
    const exists = messages.value.some(msg => msg.id === data.id)
    if (!exists) {
      const key = getChatKey(chatId)
      if (key) {
        data.content = await decryptMessage(data.content, key)
      }
      messages.value.push(data)
      scrollToBottom()
      if (data.sender_id !== currentUserId.value) markAllAsRead(chatId)
    }
  }
  ws.value.onerror = (e) => console.error('❌ WS ошибка:', e)
  ws.value.onclose = () => console.log('🔌 WS отключён')
}

const disconnectWebSocket = () => { if (ws.value) { ws.value.close(); ws.value = null } }

// === WebSocket (global) ===
const connectWebSocketGlobal = () => {
  const token = localStorage.getItem('access_token')
  if (!token) return
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/ws-global`
  wsGlobal.value = new WebSocket(wsUrl, [`Bearer ${token}`])
  wsGlobal.value.onopen = () => {
    wsGlobalRetryDelay.value = 1000
    console.log('✅ Global WS подключён')
  }
  wsGlobal.value.onmessage = (event) => {
    const data = JSON.parse(event.data)
    switch (data.type) {
      case 'chat_created': {
        if (data.chat.members && data.chat.members.includes(currentUsername.value)) {
          if (!chats.value.some(c => c.id === data.chat.id)) chats.value.push(data.chat)
        }
        break
      }
      case 'chat_updated': {
        const chat = chats.value.find(c => c.id === data.chat_id)
        if (chat) {
          chat.last_message = data.last_message
          chat.last_message_time = data.last_message_time
          if (data.sender_id !== currentUserId.value && data.chat_id !== selectedChatId.value) {
            chat.unread_count = (chat.unread_count || 0) + 1
          }
        }
        if (data.sender_id !== currentUserId.value) {
          showNotification(data.sender_username || 'Новое сообщение', data.last_message)
          if (data.chat_id !== selectedChatId.value) fetchChats()
        }
        break
      }
      case 'user_registered': {
        if (!users.value.some(u => u.id === data.user.id)) users.value.push(data.user)
        break
      }
      case 'session_created':
      case 'session_revoked':
      case 'sessions_revoked_all':
        fetchSessions()
        break
    }
  }
  wsGlobal.value.onerror = (e) => console.error('❌ Global WS ошибка:', e)
  wsGlobal.value.onclose = () => {
    const delay = wsGlobalRetryDelay.value
    wsGlobalRetryDelay.value = Math.min(wsGlobalRetryDelay.value * 2, wsGlobalMaxRetryDelay)
    setTimeout(() => {
      if (localStorage.getItem('access_token')) {
        connectWebSocketGlobal()
      }
    }, delay)
  }
}

const disconnectWebSocketGlobal = () => { if (wsGlobal.value) { wsGlobal.value.close(); wsGlobal.value = null } }

const scrollToBottom = () => {
  nextTick(() => {
    const el = document.querySelector('.messages-area')
    if (el) el.scrollTop = el.scrollHeight
  })
}

const showNotification = (title, body) => {
  if (document.hasFocus()) return
  if (Notification.permission === 'granted') {
    new Notification(title, { body: body || '', icon: '💬' })
  }
}

const formatMsgTime = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
}

// Close context menu on click anywhere
const onDocClick = () => {
  contextMenu.value.show = false
  showEmojiPicker.value = false
}

onMounted(async () => {
  await loadChatKeys()
  await fetchChats()
  connectWebSocketGlobal()
  fetchSessions()
  if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission()
  document.addEventListener('click', onDocClick)
})

watch(activeTab, (newTab) => {
  if (newTab === 'users' && users.value.length === 0) {
    fetchUsers()
  }
})

onUnmounted(() => {
  disconnectWebSocket()
  disconnectWebSocketGlobal()
  document.removeEventListener('click', onDocClick)
})
</script>

<style scoped>
.chat-view { display: flex; flex: 1 1 0; min-width: 0; height: 100vh; overflow: hidden; background: transparent; }
.chat-window-panel { flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; height: 100%; }
.chat-window { display: flex; flex-direction: column; height: 100%; min-height: 0; position: relative; }

.chat-header { padding: 16px 24px; background: linear-gradient(135deg, rgba(30,0,15,0.95), rgba(20,0,25,0.95)); border-bottom: 2px solid #ff0055; box-shadow: 0 5px 20px rgba(255,0,85,0.3); }
.chat-header-info { display: flex; align-items: center; gap: 14px; }
.chat-header-avatar { width: 42px; height: 42px; border-radius: 50%; background: linear-gradient(135deg, #ff0055, #ffdd00); display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 900; color: #000; box-shadow: 0 0 15px rgba(255,0,85,0.5); }
.chat-header-name { color: #fff; font-weight: 900; font-size: 16px; letter-spacing: 1px; }
.chat-header-encrypted { color: #00ff88; font-size: 11px; margin-top: 2px; }

.messages-area { flex: 1; min-height: 0; overflow-y: auto; padding: 20px 24px; display: flex; flex-direction: column; gap: 10px; }
.messages-spacer { flex: 1; }

.message { display: flex; align-items: center; gap: 10px; }
.message-own { justify-content: flex-end; }
.message-select-mode { cursor: pointer; }
.message-selected .message-bubble { box-shadow: 0 0 0 2px #ffdd00; }
.message-select-checkbox input { width: 18px; height: 18px; accent-color: #ff0055; cursor: pointer; }

.message-bubble { max-width: 65%; padding: 10px 14px; border-radius: 14px; position: relative; }
.message:not(.message-own) .message-bubble { background: rgba(255,0,85,0.12); border: 1px solid rgba(255,0,85,0.25); border-top-left-radius: 4px; }
.message-own .message-bubble { background: rgba(255,221,0,0.15); border: 1px solid rgba(255,221,0,0.35); border-top-right-radius: 4px; }

.forwarded-label { color: #00ccff; font-size: 11px; font-style: italic; margin-bottom: 4px; padding-bottom: 4px; border-bottom: 1px solid rgba(0,204,255,0.2); }
.reply-preview { background: rgba(255,255,255,0.06); border-left: 3px solid #ff0055; padding: 4px 8px; margin-bottom: 6px; border-radius: 4px; cursor: pointer; }
.reply-author { color: #ff0055; font-size: 11px; font-weight: 900; }
.reply-text { color: rgba(255,255,255,0.5); font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 250px; }

.message-sender { color: #ffdd00; font-size: 11px; font-weight: 900; margin-bottom: 3px; }
.message-text { color: #fff; font-size: 14px; line-height: 1.4; word-wrap: break-word; white-space: pre-wrap; }
.message-files { margin-top: 8px; display: flex; flex-direction: column; gap: 6px; }
.file-attachment { display: flex; align-items: center; gap: 10px; padding: 10px; background: rgba(0,0,0,0.3); border-radius: 8px; cursor: pointer; transition: background 0.2s; }
.file-attachment:hover { background: rgba(0,255,136,0.15); }
.file-attachment { position: relative; }
.file-delete-btn { position: absolute; top: 2px; right: 4px; width: 22px; height: 22px; border-radius: 50%; border: none; background: rgba(255,0,0,0.8); color: #fff; font-size: 16px; line-height: 1; cursor: pointer; display: flex; align-items: center; justify-content: center; opacity: 0; transition: opacity 0.2s; z-index: 2; padding: 0; }
.file-attachment:hover .file-delete-btn { opacity: 1; }
.file-delete-btn:hover { background: #ff0000; transform: scale(1.1); }
.file-icon { font-size: 24px; }
.file-thumbnail { width: 120px; height: 90px; object-fit: cover; border-radius: 6px; }
.file-thumbnail-video { width: 120px; height: 90px; object-fit: cover; border-radius: 6px; background: #000; }
.file-info { display: flex; flex-direction: column; }
.file-name { color: #00ff88; font-size: 13px; font-weight: 500; }
.file-size { color: rgba(255,255,255,0.4); font-size: 11px; }
.message-meta { display: flex; align-items: center; justify-content: flex-end; gap: 4px; margin-top: 4px; }
.message-time { color: rgba(255,255,255,0.35); font-size: 10px; }
.edited-label { color: rgba(255,255,255,0.3); font-size: 10px; font-style: italic; }
.message-status { font-size: 12px; line-height: 1; }
.read-check { color: #00ccff; }
.unread-check { color: rgba(255,255,255,0.4); }

/* Context menu */
.context-menu { position: fixed; z-index: 1000; background: rgba(20,0,30,0.97); border: 1px solid #ff0055; border-radius: 10px; padding: 6px 0; min-width: 180px; box-shadow: 0 5px 25px rgba(255,0,85,0.4); }
.context-item { padding: 10px 16px; color: #fff; font-size: 14px; cursor: pointer; transition: background 0.15s; }
.context-item:hover { background: rgba(255,0,85,0.2); }
.context-item.delete-item { color: #ff4444; }
.context-item.delete-item:hover { background: rgba(255,68,68,0.2); }

/* Forward modal */
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.7); z-index: 2000; display: flex; align-items: center; justify-content: center; }
.forward-modal { background: rgba(20,0,30,0.98); border: 2px solid #ff0055; border-radius: 16px; padding: 24px; min-width: 300px; max-height: 400px; display: flex; flex-direction: column; }
.forward-modal h3 { color: #ffdd00; margin: 0 0 16px; text-align: center; }
.forward-chat-list { flex: 1; overflow-y: auto; }
.forward-chat-item { display: flex; align-items: center; gap: 10px; padding: 10px; border-radius: 8px; cursor: pointer; color: #fff; transition: background 0.15s; }
.forward-chat-item:hover { background: rgba(255,0,85,0.2); }
.forward-chat-avatar { width: 36px; height: 36px; border-radius: 50%; background: linear-gradient(135deg, #ff0055, #ffdd00); display: flex; align-items: center; justify-content: center; font-weight: 900; color: #000; font-size: 14px; }
.forward-cancel { margin-top: 12px; padding: 8px; background: transparent; border: 1px solid rgba(255,255,255,0.2); color: #fff; border-radius: 8px; cursor: pointer; }

.image-preview-modal { position: relative; width: 90vw; height: 90vh; max-width: 1200px; display: flex; flex-direction: column; align-items: center; background: #000; border-radius: 12px; overflow: hidden; }
.image-preview-close { position: absolute; top: -40px; right: 0; background: none; border: none; color: #fff; font-size: 32px; cursor: pointer; }
.image-preview-img { max-width: 100%; max-height: calc(90vh - 80px); object-fit: contain; border-radius: 8px; }
.video-preview-player { max-width: 90vw; max-height: calc(90vh - 120px); border-radius: 8px; }
.audio-preview-player { width: 400px; margin-top: 16px; }
.file-preview-generic { font-size: 80px; margin: 40px 0; }
.file-icon-large { font-size: 80px; }
.image-preview-info { display: flex; align-items: center; gap: 16px; margin-top: 12px; color: #fff; }
.image-preview-filename { font-weight: 600; }
.image-preview-size { color: rgba(255,255,255,0.6); }
.image-preview-download { padding: 8px 16px; background: #ff0055; border: none; color: #fff; border-radius: 8px; cursor: pointer; font-weight: 600; }
.image-preview-download:hover { background: #ffdd00; color: #000; }
.image-preview-delete { padding: 8px 16px; background: #ff2222; border: none; color: #fff; border-radius: 8px; cursor: pointer; font-weight: 600; }
.image-preview-delete:hover { background: #cc0000; }

.selection-toolbar { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 24px; background: rgba(255,221,0,0.08); border-top: 1px solid rgba(255,221,0,0.25); }
.selection-info { color: #ffdd00; font-size: 13px; font-weight: 800; }
.selection-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.selection-btn { padding: 8px 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.2); background: rgba(255,0,85,0.16); color: #fff; cursor: pointer; }
.selection-btn.delete { background: rgba(255,68,68,0.18); }
.selection-btn.ghost { background: transparent; }
.selection-btn:disabled { opacity: 0.45; cursor: not-allowed; }

/* Action banner (reply/edit) */
.action-banner { display: flex; align-items: center; padding: 8px 24px; background: rgba(255,0,85,0.1); border-top: 1px solid rgba(255,0,85,0.3); }
.action-banner-info { flex: 1; overflow: hidden; }
.action-banner-label { color: #ff0055; font-size: 12px; font-weight: 900; display: block; }
.action-banner-text { color: rgba(255,255,255,0.5); font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; }
.action-banner-close { background: none; border: none; color: rgba(255,255,255,0.5); font-size: 18px; cursor: pointer; padding: 4px 8px; }

/* Input area */
.message-input-area { display: flex; gap: 10px; padding: 16px 24px; background: linear-gradient(135deg, rgba(30,0,15,0.95), rgba(20,0,25,0.95)); border-top: 2px solid #ff0055; align-items: flex-end; position: relative; overflow: visible; }
.emoji-toggle-btn { width: 46px; height: 46px; border-radius: 50%; background: transparent; border: 2px solid rgba(255,0,85,0.5); color: #fff; font-size: 22px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: all 0.2s; flex-shrink: 0; }
.emoji-toggle-btn:hover { border-color: #ffdd00; }
.file-toggle-btn { width: 46px; height: 46px; border-radius: 50%; background: transparent; border: 2px solid rgba(255,0,85,0.5); color: #fff; font-size: 22px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: all 0.2s; flex-shrink: 0; }
.file-toggle-btn:hover { border-color: #00ff88; }
.input-wrapper { flex: 1; position: relative; }
.message-input { width: 100%; padding: 12px 18px 28px; background: rgba(0,0,0,0.6); border: 2px solid rgba(255,0,85,0.5); border-radius: 22px; color: #fff; font-size: 14px; outline: none; transition: all 0.2s ease; resize: none; overflow-y: auto; max-height: 120px; font-family: inherit; line-height: 1.4; box-sizing: border-box; }
.message-input:focus { border-color: #ffdd00; box-shadow: 0 0 15px rgba(255,221,0,0.3); }
.message-input::placeholder { color: rgba(255,255,255,0.3); }
.char-counter { position: absolute; right: 16px; bottom: 10px; font-size: 11px; color: rgba(255,255,255,0.25); pointer-events: none; background: rgba(20,0,30,0.85); padding: 1px 6px; border-radius: 10px; }
.char-warning { color: #ff4444; }
.send-btn { width: 46px; height: 46px; border-radius: 50%; background: linear-gradient(135deg, #ff0055, #ffdd00); border: none; color: #000; font-size: 18px; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: all 0.2s ease; flex-shrink: 0; }
.send-btn:hover { transform: scale(1.1); box-shadow: 0 0 25px rgba(255,0,85,0.6); }

/* Emoji picker */
.emoji-picker { position: absolute; left: 24px; bottom: calc(100% + 12px); width: min(360px, calc(100% - 94px)); max-height: 220px; overflow-y: auto; z-index: 2500; background: rgba(20,0,30,0.98); border: 2px solid #ff0055; border-radius: 16px; padding: 12px; box-shadow: 0 5px 30px rgba(255,0,85,0.4); }
.emoji-grid { display: grid; grid-template-columns: repeat(10, 1fr); gap: 4px; }
.emoji-item { font-size: 22px; cursor: pointer; text-align: center; padding: 4px; border-radius: 6px; transition: background 0.15s; }
.emoji-item:hover { background: rgba(255,0,85,0.2); }

/* Message highlight animation */
@keyframes highlightPulse {
  0% { box-shadow: 0 0 0 3px #ffdd00; }
  50% { box-shadow: 0 0 20px 5px #ffdd00; }
  100% { box-shadow: 0 0 0 3px transparent; }
}
.message-highlight .message-bubble {
  animation: highlightPulse 2s ease-out;
}

.loading-msg, .no-messages { text-align: center; padding: 50px; color: rgba(255,255,255,0.35); }
.no-messages .hint { font-size: 13px; margin-top: 8px; color: rgba(255,255,255,0.2); }

.chat-placeholder { display: flex; align-items: center; justify-content: center; flex: 1; min-height: 0; background: transparent; }

@media (max-width: 768px) {
  .chat-view { height: calc(100vh - 52px); }
  .chat-header { padding: 10px 12px; }
  .chat-header-name { font-size: 14px; }
  .chat-header-avatar { width: 34px; height: 34px; font-size: 14px; }
  .messages-area { padding: 12px; gap: 8px; }
  .message-bubble { max-width: 85%; padding: 8px 12px; }
  .message-text { font-size: 13px; }
  .file-thumbnail, .file-thumbnail-video { width: 80px; height: 60px; }
  .message-input-area { padding: 10px 12px; gap: 6px; }
  .emoji-toggle-btn, .file-toggle-btn, .send-btn { width: 38px; height: 38px; font-size: 16px; }
  .message-input { padding: 10px 14px 24px; font-size: 13px; }
  .char-counter { right: 12px; bottom: 8px; font-size: 10px; }
  .emoji-picker { left: 12px; width: min(300px, calc(100% - 80px)); }
  .emoji-grid { grid-template-columns: repeat(8, 1fr); }
  .emoji-item { font-size: 18px; }
  .selection-toolbar { padding: 8px 12px; flex-direction: column; gap: 6px; }
  .selection-actions { width: 100%; justify-content: center; }
  .action-banner { padding: 6px 12px; }
  .forward-modal { min-width: unset; width: 90%; }
  .image-preview-modal { width: 95vw; }
  .image-preview-info { flex-wrap: wrap; gap: 8px; justify-content: center; }
  .audio-preview-player { width: 100%; }
  .context-menu { min-width: 150px; }
}
.placeholder-content { text-align: center; color: rgba(255,255,255,0.35); }
.placeholder-icon { font-size: 72px; margin-bottom: 16px; }
.placeholder-content h2 { color: #ffdd00; text-shadow: 0 0 20px rgba(255,221,0,0.5); margin-bottom: 8px; font-size: 28px; font-weight: 900; }
.placeholder-content p { font-size: 14px; color: rgba(255,255,255,0.4); }
</style>
