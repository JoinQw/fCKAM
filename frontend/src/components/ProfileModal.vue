<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal">
      <button class="close-btn" @click="$emit('close')">✕</button>

      <div class="modal-header">
        <div class="profile-avatar">{{ user.username.charAt(0).toUpperCase() }}</div>
        <h2>{{ user.username }}</h2>
      </div>

      <div class="profile-fields">
        <div class="field">
          <label>Email</label>
          <div class="value">{{ user.email || 'Не указан' }}</div>
        </div>
        <div class="field">
          <label>Статус</label>
          <div class="value online">Активен</div>
        </div>
      </div>

      <div class="modal-actions">
        <button class="edit-btn" @click="showEdit = true">✏️ Редактировать</button>
        <button class="logout-btn" @click="handleLogout">🚪 Выйти</button>
      </div>

      <!-- Редактирование -->
      <div v-if="showEdit" class="edit-overlay">
        <h3>Редактировать профиль</h3>
        <form @submit.prevent="saveProfile">
          <input v-model="editUsername" placeholder="Имя пользователя" required />
          <input v-model="editEmail" type="email" placeholder="Email" />
          <div class="edit-actions">
            <button type="submit" class="save-btn">Сохранить</button>
            <button type="button" class="cancel-btn" @click="showEdit = false">Отмена</button>
          </div>
        </form>
      </div>
    </div>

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
import { useRouter } from 'vue-router'
import axios from 'axios'
import ConfirmationModal from './ConfirmationModal.vue'

const emit = defineEmits(['close'])
const router = useRouter()

const user = ref({ username: '', email: '', is_active: true })
const showEdit = ref(false)
const editUsername = ref('')
const editEmail = ref('')

const confirmModal = ref({ show: false, title: '', message: '' })

function showAlert(title, message) {
  confirmModal.value = { show: true, title, message }
}

function handleConfirm() {
  confirmModal.value.show = false
}

const fetchProfile = async () => {
  try {
    const res = await axios.get('/users/me')
    user.value = res.data
    editUsername.value = res.data.username
    editEmail.value = res.data.email || ''
  } catch (e) {
    console.error('Ошибка профиля:', e)
  }
}

const saveProfile = async () => {
  try {
    const data = {}
    if (editUsername.value !== user.value.username) data.username = editUsername.value
    if (editEmail.value !== user.value.email) data.email = editEmail.value || null

    if (Object.keys(data).length) {
      const res = await axios.put('/users/me', data)
      user.value = res.data
      editUsername.value = res.data.username
      editEmail.value = res.data.email || ''
    }
    showEdit.value = false
  } catch (e) {
    const detail = e.response?.data?.detail
    showAlert('Ошибка', Array.isArray(detail) ? 'Проверьте введённые данные' : (detail || 'Ошибка'))
  }
}

const handleLogout = async () => {
  try {
    await axios.delete('/sessions/')
  } catch (error) {
    console.error('Ошибка выхода со всех устройств:', error)
  } finally {
    localStorage.clear()
    window.location.href = '/login'
  }
}

onMounted(fetchProfile)
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.75);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 500;
  animation: fadeIn 0.2s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal {
  background: rgba(30, 0, 10, 0.97);
  border: 3px solid #ff0055;
  border-radius: 18px;
  padding: 30px;
  width: 90%;
  max-width: 420px;
  box-shadow: 0 0 60px rgba(255, 0, 85, 0.4), 0 0 120px rgba(255, 0, 85, 0.2);
  position: relative;
  animation: slideUp 0.3s ease;
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(30px); }
  to { opacity: 1; transform: translateY(0); }
}

.close-btn {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: rgba(255, 0, 85, 0.2);
  border: 1px solid rgba(255, 0, 85, 0.4);
  color: #ff0055;
  font-size: 14px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
}

.close-btn:hover {
  background: #ff0055;
  color: #fff;
}

.modal-header {
  text-align: center;
  margin-bottom: 24px;
}

.profile-avatar {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 36px;
  font-weight: bold;
  color: #000;
  margin: 0 auto 14px;
  box-shadow: 0 0 25px rgba(255, 0, 222, 0.4);
}

.modal-header h2 {
  color: #ffd700;
  margin: 0;
  font-size: 22px;
  text-shadow: 0 0 10px rgba(255, 215, 0, 0.4);
}

.profile-fields {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-bottom: 24px;
}

.field label {
  color: rgba(255, 255, 255, 0.4);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.field .value {
  color: #fff;
  font-size: 16px;
  font-weight: 600;
  margin-top: 4px;
}

.field .value.online {
  color: #00ff88;
}

.modal-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.edit-btn, .logout-btn {
  width: 100%;
  padding: 12px;
  border: none;
  border-radius: 10px;
  font-size: 15px;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.2s ease;
}

.edit-btn {
  background: linear-gradient(135deg, #ff00de, #ffd700);
  color: #000;
}

.edit-btn:hover {
  transform: scale(1.02);
  box-shadow: 0 0 15px rgba(255, 0, 222, 0.4);
}

.logout-btn {
  background: rgba(255, 0, 85, 0.15);
  border: 1px solid rgba(255, 0, 85, 0.4);
  color: #ff0055;
}

.logout-btn:hover {
  background: #ff0055;
  color: #fff;
}

/* Редактирование */
.edit-overlay {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid rgba(255, 0, 222, 0.2);
  animation: slideUp 0.2s ease;
}

.edit-overlay h3 {
  color: #ffd700;
  text-align: center;
  margin: 0 0 16px;
  font-size: 16px;
}

.edit-overlay input {
  width: 100%;
  padding: 11px 14px;
  margin: 8px 0;
  background: rgba(0, 0, 0, 0.4);
  border: 1px solid rgba(255, 0, 222, 0.3);
  border-radius: 8px;
  color: #fff;
  font-size: 14px;
  outline: none;
  transition: all 0.2s ease;
}

.edit-overlay input:focus {
  border-color: #ffd700;
  box-shadow: 0 0 10px rgba(255, 215, 0, 0.2);
}

.edit-actions {
  display: flex;
  gap: 10px;
  margin-top: 12px;
}

.save-btn, .cancel-btn {
  flex: 1;
  padding: 10px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: bold;
  cursor: pointer;
  border: none;
  transition: all 0.2s ease;
}

.save-btn {
  background: linear-gradient(135deg, #00ff88, #00cc66);
  color: #000;
}

.save-btn:hover {
  box-shadow: 0 0 15px rgba(0, 255, 136, 0.4);
}

.cancel-btn {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #fff;
}

.cancel-btn:hover {
  background: rgba(255, 255, 255, 0.2);
}
</style>
