<template>
  <div class="app-layout">
    <!-- Авторизован — показываем чаты -->
    <template v-if="isAuthenticated">
      <Sidebar
        v-model="activeTab"
        @open-profile="showProfile = true"
      />
      <main class="main-content">
        <ChatView :tab="activeTab" />
        <ProfileModal v-if="showProfile" @close="showProfile = false" />
      </main>
    </template>

    <!-- Не авторизован — роутер -->
    <main class="auth-content" v-else>
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import Sidebar from './components/Sidebar.vue'
import ChatView from './components/ChatView.vue'
import ProfileModal from './components/ProfileModal.vue'
import { loadChatKeys } from './utils/encryption.js'

const isAuthenticated = ref(!!localStorage.getItem('access_token'))
const activeTab = ref('chats')
const showProfile = ref(false)

onMounted(async () => {
  await loadChatKeys()
  
  const checkAuth = async () => {
    const wasAuth = isAuthenticated.value
    isAuthenticated.value = !!localStorage.getItem('access_token')
    if (!wasAuth && isAuthenticated.value) {
      await loadChatKeys()
    }
  }
  window.addEventListener('storage', checkAuth)
  window.updateAuthState = checkAuth
})
</script>

<style>
.app-layout {
  display: flex;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
}

.main-content {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  position: relative;
  overflow: hidden;
}

.auth-content {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
}

@media (max-width: 768px) {
  .app-layout {
    flex-direction: column;
  }

  .main-content {
    height: calc(100vh - 52px);
  }

  .auth-content {
    padding: 16px;
    align-items: flex-start;
    padding-top: 24px;
  }
}
</style>
