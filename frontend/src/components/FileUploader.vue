<template>
  <div class="file-uploader">
    <div
      class="drop-zone"
      :class="{ 'drop-zone-active': isDragging, 'drop-zone-visible': showUploader }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="handleDrop"
      @click="openFileDialog"
    >
      <input
        type="file"
        ref="fileInput"
        multiple
        :accept="acceptedTypes"
        @change="handleFileSelect"
        class="file-input"
      />
      <div class="drop-zone-content">
        <span class="drop-icon">📎</span>
        <span class="drop-text">Перетащите файлы или нажмите для выбора</span>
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
    <div v-if="selectedFiles.length > 0" class="selected-files">
      <div
        v-for="(file, index) in selectedFiles"
        :key="index"
        class="file-item"
      >
        <span class="file-icon">{{ getFileIcon(file.type) }}</span>
        <span class="file-name">{{ file.name }}</span>
        <span class="file-size">{{ formatFileSize(file.size) }}</span>
        <button class="file-remove" @click="removeFile(index)">✕</button>
      </div>
      <div class="file-actions">
        <button class="btn-upload" @click="uploadFiles" :disabled="uploading">
          {{ uploading ? 'Загрузка...' : 'Отправить' }}
        </button>
        <button class="btn-cancel" @click="clearFiles">Отмена</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import axios from 'axios'
import { getChatKey } from '../utils/encryption.js'
import ConfirmationModal from './ConfirmationModal.vue'

const props = defineProps({
  chatId: {
    type: Number,
    required: true
  },
  showUploader: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['filesUploaded', 'close'])

const fileInput = ref(null)
const selectedFiles = ref([])
const isDragging = ref(false)
const uploading = ref(false)

const confirmModal = ref({ show: false, title: '', message: '' })

function showAlert(title, message) {
  confirmModal.value = { show: true, title, message }
}

function handleConfirm() {
  confirmModal.value.show = false
}

const acceptedTypes = 'image/*,.pdf,.doc,.docx,.xls,.xlsx,.txt,.zip,.rar,.7z,.tar,.gz,.mp3,.wav,.ogg,.flac,.mp4,.webm,.mkv'

function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function getFileIcon(mimeType) {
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

function openFileDialog() {
  fileInput.value?.click()
}

function handleFileSelect(event) {
  const files = Array.from(event.target.files)
  addFiles(files)
  event.target.value = ''
}

function handleDrop(event) {
  isDragging.value = false
  const files = Array.from(event.dataTransfer.files)
  addFiles(files)
}

function addFiles(files) {
  const maxSize = 50 * 1024 * 1024
  for (const file of files) {
    if (file.size <= maxSize) {
      selectedFiles.value.push(file)
    }
  }
}

function removeFile(index) {
  selectedFiles.value.splice(index, 1)
}

function clearFiles() {
  selectedFiles.value = []
  emit('close')
}

async function uploadFiles() {
  const key = getChatKey(props.chatId)
  if (!key) {
    showAlert('Ошибка', 'Нет ключа шифрования для этого чата')
    return
  }

  uploading.value = true
  const uploadedFileIds = []

  try {
    for (const file of selectedFiles.value) {
      const formData = new FormData()
      formData.append('file', file)

      const response = await axios.post('/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })

      uploadedFileIds.push(response.data.id)
    }

    emit('filesUploaded', uploadedFileIds)
    clearFiles()
  } catch (error) {
    console.error('Upload error:', error)
    showAlert('Ошибка', 'Ошибка загрузки файлов')
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
.file-uploader {
  position: relative;
}

.drop-zone {
  display: none;
  border: 2px dashed #444;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  cursor: pointer;
  background: #1a1a2e;
  transition: all 0.2s;
}

.drop-zone-visible {
  display: block;
}

.drop-zone-active {
  border-color: #00ff88;
  background: #1a2e2e;
}

.drop-zone:hover {
  border-color: #00ff88;
}

.file-input {
  display: none;
}

.drop-icon {
  font-size: 32px;
  display: block;
  margin-bottom: 8px;
}

.drop-text {
  color: #888;
  font-size: 14px;
}

.selected-files {
  background: #1a1a2e;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 8px;
}

.file-item {
  display: flex;
  align-items: center;
  padding: 8px;
  background: #252540;
  border-radius: 6px;
  margin-bottom: 6px;
}

.file-icon {
  font-size: 20px;
  margin-right: 10px;
}

.file-name {
  flex: 1;
  color: #fff;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  color: #888;
  font-size: 12px;
  margin: 0 10px;
}

.file-remove {
  background: none;
  border: none;
  color: #ff5555;
  cursor: pointer;
  font-size: 16px;
  padding: 4px 8px;
}

.file-remove:hover {
  color: #ff0000;
}

.file-actions {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.btn-upload {
  background: #00ff88;
  color: #000;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  font-weight: bold;
}

.btn-upload:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-cancel {
  background: #444;
  color: #fff;
  border: none;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
}
</style>