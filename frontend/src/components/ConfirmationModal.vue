<template>
  <div v-if="show" class="modal-overlay" @click.self="onCancel">
    <div class="modal" :class="type">
      <h3 v-if="title" class="modal-title">{{ title }}</h3>
      <p class="modal-message">{{ message }}</p>
      <div class="modal-actions">
        <button v-if="type !== 'alert'" class="btn-cancel" @click="onCancel">{{ cancelText }}</button>
        <button class="btn-confirm" @click="onConfirm">{{ confirmText }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  show: { type: Boolean, default: false },
  title: { type: String, default: '' },
  message: { type: String, default: '' },
  confirmText: { type: String, default: 'Да' },
  cancelText: { type: String, default: 'Отмена' },
  type: { type: String, default: 'confirm' }
})

const emit = defineEmits(['confirm', 'cancel'])

const onConfirm = () => emit('confirm')
const onCancel = () => emit('cancel')
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.75);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 5000;
  animation: fadeIn 0.15s ease;
  padding: 20px;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal {
  background: rgba(20, 0, 30, 0.98);
  border: 2px solid #ff0055;
  border-radius: 16px;
  padding: 28px 24px 20px;
  width: 100%;
  max-width: 400px;
  box-shadow: 0 0 40px rgba(255, 0, 85, 0.4), 0 0 80px rgba(255, 0, 85, 0.2);
  animation: slideUp 0.2s ease;
}

.modal.alert {
  border-color: #ffdd00;
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.modal-title {
  color: #ffdd00;
  margin: 0 0 12px;
  font-size: 18px;
  text-align: center;
}

.modal-message {
  color: rgba(255, 255, 255, 0.85);
  font-size: 15px;
  line-height: 1.4;
  text-align: center;
  margin: 0 0 20px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
}

.btn-cancel, .btn-confirm {
  flex: 1;
  padding: 12px 16px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
  border: none;
  transition: all 0.15s ease;
  max-width: 160px;
}

.btn-cancel {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: #fff;
}

.btn-cancel:hover {
  background: rgba(255, 255, 255, 0.15);
}

.btn-confirm {
  background: linear-gradient(135deg, #ff0055, #ffdd00);
  color: #000;
}

.btn-confirm:hover {
  transform: scale(1.04);
  box-shadow: 0 0 20px rgba(255, 0, 85, 0.5);
}
</style>
