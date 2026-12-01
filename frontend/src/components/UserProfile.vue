<template>
  <div class="container profile-container">
    <h2>👤 Профиль</h2>
    <div class="profile-card">
      <div class="profile-avatar-large">
        {{ user.username.charAt(0).toUpperCase() }}
      </div>
      <div class="profile-details">
        <div class="profile-field">
          <label>Имя пользователя</label>
          <div class="profile-value">{{ user.username }}</div>
        </div>
        <div class="profile-field">
          <label>Email</label>
          <div class="profile-value">{{ user.email || 'Не указан' }}</div>
        </div>
        <div class="profile-field">
          <label>Статус</label>
          <div class="profile-value online">Активен</div>
        </div>
      </div>
    </div>
    <button class="edit-btn" @click="showEdit = true">✏️ Редактировать</button>

    <!-- Модальное окно редактирования -->
    <div v-if="showEdit" class="modal-overlay" @click.self="showEdit = false">
      <div class="modal">
        <h3>Редактировать профиль</h3>
        <form @submit.prevent="saveProfile">
          <input v-model="editUsername" placeholder="Имя пользователя" required />
          <input v-model="editEmail" type="email" placeholder="Email" />
          <div class="modal-actions">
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
import axios from 'axios'
import ConfirmationModal from './ConfirmationModal.vue'

const user = ref({
  username: '',
  email: '',
  is_active: true
})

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
    const response = await axios.get('/users/me')
    user.value = response.data
    localStorage.setItem('username', response.data.username)
    localStorage.setItem('user_id', response.data.id)
  } catch (error) {
    console.error('Ошибка загрузки профиля:', error)
  }
}

const saveProfile = async () => {
  try {
    const updateData = {}
    if (editUsername.value !== user.value.username) {
      updateData.username = editUsername.value
    }
    if (editEmail.value !== user.value.email) {
      updateData.email = editEmail.value || null
    }
    
    if (Object.keys(updateData).length > 0) {
      const response = await axios.put('/users/me', updateData)
      user.value = response.data
      localStorage.setItem('username', response.data.username)
      localStorage.setItem('user_id', response.data.id)
    }
    
    showEdit.value = false
  } catch (error) {
    console.error('Ошибка обновления:', error)
    const detail = error.response?.data?.detail
    showAlert('Ошибка', Array.isArray(detail) ? 'Проверьте введённые данные' : (detail || 'Ошибка обновления профиля'))
  }
}

onMounted(() => {
  fetchProfile()
})
</script>

<style scoped>
.profile-container {
  max-width: 600px;
}

.profile-card {
  display: flex;
  gap: 30px;
  padding: 30px;
  background: rgba(0, 0, 0, 0.4);
  border: 2px solid rgba(255, 0, 222, 0.3);
  border-radius: 16px;
  margin-bottom: 20px;
}

.profile-avatar-large {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 48px;
  font-weight: bold;
  color: #000;
  flex-shrink: 0;
  box-shadow: 0 0 30px rgba(255, 0, 222, 0.5);
}

.profile-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 18px;
  justify-content: center;
}

.profile-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.profile-field label {
  color: rgba(255, 255, 255, 0.5);
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.profile-value {
  color: #fff;
  font-size: 17px;
  font-weight: bold;
}

.profile-value.online {
  color: #00ff88;
  text-shadow: 0 0 10px rgba(0, 255, 136, 0.5);
}

.edit-btn {
  width: 100%;
  padding: 14px;
  margin: 0;
  background: linear-gradient(135deg, #ff00de, #ffd700);
  border: none;
  border-radius: 10px;
  color: #000;
  font-weight: bold;
  font-size: 16px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.edit-btn:hover {
  transform: scale(1.03);
  box-shadow: 0 0 25px #ff00de;
}

/* Модальное окно */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: rgba(20, 0, 30, 0.95);
  border: 2px solid #ff00de;
  border-radius: 16px;
  padding: 30px;
  width: 90%;
  max-width: 400px;
  box-shadow: 0 0 40px rgba(255, 0, 222, 0.4);
  animation: slideIn 0.3s ease-out;
}

@keyframes slideIn {
  from { opacity: 0; transform: translateY(-20px); }
  to { opacity: 1; transform: translateY(0); }
}

.modal h3 {
  color: #ffd700;
  text-align: center;
  margin-bottom: 20px;
  font-size: 20px;
}

.modal input {
  width: 100%;
  padding: 14px 16px;
  margin: 10px 0;
  background: rgba(0, 0, 0, 0.5);
  border: 2px solid rgba(255, 0, 222, 0.5);
  border-radius: 10px;
  color: #fff;
  font-size: 15px;
  outline: none;
  transition: all 0.3s ease;
}

.modal input:focus {
  border-color: #ffd700;
  box-shadow: 0 0 15px rgba(255, 215, 0, 0.3);
}

.modal-actions {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.save-btn {
  flex: 1;
  background: linear-gradient(135deg, #00ff88, #00cc66);
}

.cancel-btn {
  flex: 1;
  background: rgba(255, 255, 255, 0.1);
  border: 2px solid rgba(255, 255, 255, 0.3);
  color: #fff;
}

@media (max-width: 768px) {
  .profile-card { flex-direction: column; align-items: center; text-align: center; gap: 16px; padding: 20px; }
  .profile-avatar-large { width: 72px; height: 72px; font-size: 36px; }
  .modal { padding: 20px; }
}
</style>
