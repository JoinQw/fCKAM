<template>
  <aside class="sidebar">
    <!-- Логотип -->
    <div class="sidebar-logo">
      <span>💬</span>
    </div>

    <!-- Навигация -->
    <nav class="sidebar-nav">
      <div
        class="nav-item"
        :class="{ active: modelValue === 'chats' }"
        @click="setTab('chats')"
      >
        <span class="nav-icon">💬</span>
        <div class="tooltip">Чаты</div>
      </div>
      <div
        class="nav-item"
        :class="{ active: modelValue === 'users' }"
        @click="setTab('users')"
      >
        <span class="nav-icon">👥</span>
        <div class="tooltip">Пользователи</div>
      </div>
      <div
        class="nav-item"
        :class="{ active: modelValue === 'sessions' }"
        @click="setTab('sessions')"
      >
        <span class="nav-icon">🔐</span>
        <div class="tooltip">Сессии</div>
      </div>
    </nav>

    <!-- Профиль внизу -->
    <div class="sidebar-footer">
      <div class="nav-item" @click="openProfile">
        <span class="nav-icon">⚙</span>
        <div class="tooltip">Профиль</div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, defineProps, defineEmits } from 'vue'

const props = defineProps({
  modelValue: {
    type: String,
    default: 'chats'
  }
})

const emit = defineEmits(['update:modelValue', 'open-profile'])

const setTab = (tab) => {
  emit('update:modelValue', tab)
}

const openProfile = () => {
  emit('open-profile')
}
</script>

<style scoped>
.sidebar {
  width: 64px;
  min-width: 64px;
  height: 100vh;
  background: linear-gradient(180deg, #1a0000, #0d0008, #150010);
  border-right: 2px solid #ff0055;
  box-shadow: 5px 0 25px rgba(255, 0, 85, 0.4);
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  z-index: 100;
}

.sidebar-logo {
  width: 48px;
  height: 48px;
  margin: 12px 0 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(255, 0, 85, 0.3), rgba(255, 221, 0, 0.3));
  box-shadow: 0 0 25px rgba(255, 0, 85, 0.5), 0 0 50px rgba(255, 0, 85, 0.2);
}

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 10px;
}

.sidebar-footer {
  padding-bottom: 15px;
  border-top: 1px solid rgba(255, 0, 85, 0.2);
  padding-top: 10px;
  width: 100%;
  display: flex;
  justify-content: center;
}

.nav-item {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s ease;
  position: relative;
}

.nav-item:hover {
  background: rgba(255, 0, 85, 0.25);
  box-shadow: 0 0 20px rgba(255, 0, 85, 0.4);
  transform: scale(1.1);
}

.nav-item.active {
  background: linear-gradient(135deg, rgba(255, 0, 85, 0.5), rgba(255, 221, 0, 0.3));
  box-shadow: 0 0 20px rgba(255, 0, 85, 0.6), 0 0 40px rgba(255, 0, 85, 0.3);
  transform: scale(1.05);
}

.tooltip {
  position: absolute;
  left: 60px;
  background: rgba(40, 0, 10, 0.95);
  color: #ffdd00;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
  transform: translateX(-5px);
  border: 1px solid #ff0055;
  box-shadow: 0 0 15px rgba(255, 0, 85, 0.4);
  z-index: 200;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.nav-item:hover .tooltip {
  opacity: 1;
  transform: translateX(0);
}

@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    bottom: 0;
    left: 0;
    width: 100%;
    height: 52px;
    min-width: unset;
    flex-direction: row;
    border-right: none;
    border-top: 2px solid #ff0055;
    box-shadow: 0 -5px 25px rgba(255, 0, 85, 0.4);
    padding: 0 12px;
  }

  .sidebar-logo {
    display: none;
  }

  .sidebar-nav {
    flex-direction: row;
    padding: 0;
    gap: 0;
    justify-content: center;
    flex: 1;
  }

  .sidebar-footer {
    border-top: none;
    padding: 0;
    width: auto;
  }

  .nav-item {
    width: 44px;
    height: 44px;
  }

  .nav-item:hover {
    transform: none;
  }

  .nav-item.active {
    transform: none;
  }

  .tooltip {
    display: none;
  }
}
</style>
