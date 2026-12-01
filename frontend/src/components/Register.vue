<template>
  <div class="container">
    <h2>Регистрация</h2>

    <!-- Шаг 1: Форма регистрации -->
    <form v-if="!registered" @submit.prevent="register">
      <input type="text" v-model="username" placeholder="Username" autocomplete="username" required />

      <input type="email" v-model="email" placeholder="Email" autocomplete="email" required />

      <div class="password-wrapper">
        <input
          :type="passwordVisible ? 'text' : 'password'"
          v-model="password"
          placeholder="Password"
          autocomplete="new-password"
          required
          @input="calcStrength"
        />
        <button type="button" class="toggle-pass" @click="passwordVisible = !passwordVisible">
          {{ passwordVisible ? '🙈' : '👁' }}
        </button>
      </div>

      <!-- Индикатор сложности пароля -->
      <div v-if="password.length > 0" class="strength-meter">
        <div class="strength-bar">
          <div
            class="strength-fill"
            :class="strengthClass"
            :style="{ width: (strengthScore / 5) * 100 + '%' }"
          ></div>
        </div>
        <span class="strength-label" :class="strengthClass">{{ strengthLabel }}</span>
      </div>
      <ul v-if="password.length > 0" class="criteria-list">
        <li :class="criteria.minLength">Минимум 12 символов</li>
        <li :class="criteria.hasUpper">Заглавная буква</li>
        <li :class="criteria.hasLower">Строчная буква</li>
        <li :class="criteria.hasDigit">Цифра</li>
        <li :class="criteria.hasSpecial">Спецсимвол</li>
      </ul>

      <button type="submit" :disabled="registering">{{ registering ? 'Регистрация...' : 'Зарегистрироваться' }}</button>
    </form>

    <!-- Шаг 2: Подтверждение email по коду -->
    <div v-else-if="registered && !codeConfirmed" class="confirm-step">
      <div class="code-display">
        <p class="code-label">Ваш код подтверждения:</p>
        <div class="code-value">{{ confirmationCode }}</div>
        <p class="code-hint">Код автоматически вставлен. Нажмите «Подтвердить» для завершения.</p>
      </div>

      <input type="hidden" v-model="confirmCode" />

      <button class="confirm-btn" @click="confirmEmail" :disabled="confirming">
        {{ confirming ? 'Подтверждение...' : 'Подтвердить email' }}
      </button>

      <button
        v-if="!canResend"
        class="resend-btn disabled"
        disabled
      >
        Запросить новый код ({{ countdown }}с)
      </button>
      <button
        v-else
        class="resend-btn"
        @click="resendCode"
        :disabled="resending"
      >
        {{ resending ? 'Генерация...' : 'Запросить новый код' }}
      </button>

      <p v-if="confirmError" class="error">{{ confirmError }}</p>
    </div>

    <!-- Шаг 3: Подтверждено -->
    <div v-else class="success-message">
      ✅ Email успешно подтверждён!<br/>
      Сейчас вы будете перенаправлены на страницу входа.
      <p><router-link to="/login">Перейти сейчас</router-link></p>
    </div>

    <p v-if="!registered">Уже есть аккаунт? <router-link to="/login">Войти</router-link></p>
    <p class="error" v-if="errorMsg && !registered">{{ errorMsg }}</p>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const username = ref('')
const email = ref('')
const password = ref('')
const passwordVisible = ref(false)
const errorMsg = ref('')
const registered = ref(false)
const registering = ref(false)
const confirmationCode = ref('')
const confirmCode = ref('')
const confirmError = ref('')
const confirming = ref(false)
const codeConfirmed = ref(false)
const canResend = ref(false)
const countdown = ref(60)
const resending = ref(false)
const router = useRouter()
let countdownInterval = null

const strengthScore = ref(0)

const criteria = reactive({
  minLength: false,
  hasUpper: false,
  hasLower: false,
  hasDigit: false,
  hasSpecial: false
})

const strengthClass = computed(() => {
  const s = strengthScore.value
  if (s <= 1) return 'weak'
  if (s <= 3) return 'moderate'
  return 'strong'
})

const strengthLabel = computed(() => {
  const s = strengthScore.value
  if (s <= 1) return 'Лёгкий'
  if (s <= 3) return 'Средний'
  return 'Сложный'
})

const calcStrength = () => {
  const p = password.value
  criteria.minLength = p.length >= 12
  criteria.hasUpper = /[A-Z]/.test(p)
  criteria.hasLower = /[a-z]/.test(p)
  criteria.hasDigit = /\d/.test(p)
  criteria.hasSpecial = /[!@#$%^&*(),.?":{}|<>\-_+=~]/.test(p)
  strengthScore.value = [criteria.minLength, criteria.hasUpper, criteria.hasLower, criteria.hasDigit, criteria.hasSpecial].filter(Boolean).length
}

const register = async () => {
  errorMsg.value = ''
  if (!email.value) {
    errorMsg.value = 'Email обязателен для регистрации'
    return
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value)) {
    errorMsg.value = 'Неверный формат email'
    return
  }
  if (!/^[a-zA-Z0-9_-]+$/.test(username.value)) {
    errorMsg.value = 'Username может содержать только буквы, цифры, _ и -'
    return
  }
  if (username.value.length < 3 || username.value.length > 32) {
    errorMsg.value = 'Username должен быть от 3 до 32 символов'
    return
  }
  registering.value = true
  try {
    const response = await axios.post('/auth/register', {
      username: username.value,
      email: email.value,
      password: password.value
    })
    if (response.status === 201) {
      confirmationCode.value = response.data.confirmation_code
      confirmCode.value = response.data.confirmation_code
      registered.value = true
      startCountdown()
    }
  } catch (error) {
    const status = error.response?.status
    const errorMap = { 400: 'Ошибка регистрации', 409: 'Пользователь уже существует', 422: 'Проверьте введённые данные' }
    const detail = error.response?.data?.detail
    if (Array.isArray(detail)) {
      errorMsg.value = errorMap[status] || 'Ошибка регистрации'
    } else {
      errorMsg.value = detail || errorMap[status] || 'Ошибка регистрации'
    }
  } finally {
    registering.value = false
  }
}

const confirmEmail = async () => {
  confirmError.value = ''
  confirming.value = true
  try {
    const response = await axios.get(`/auth/confirm-email?token=${confirmCode.value}`)
    if (response.status === 200) {
      codeConfirmed.value = true
      if (countdownInterval) clearInterval(countdownInterval)
      setTimeout(() => {
        router.push('/login?confirmed=true')
      }, 2000)
    }
  } catch (error) {
    const confirmDetail = error.response?.data?.detail
    confirmError.value = Array.isArray(confirmDetail) ? 'Ошибка подтверждения' : (confirmDetail || 'Ошибка подтверждения')
  } finally {
    confirming.value = false
  }
}

const startCountdown = () => {
  canResend.value = false
  countdown.value = 60
  countdownInterval = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      canResend.value = true
      clearInterval(countdownInterval)
    }
  }, 1000)
}

const resendCode = async () => {
  if (!canResend.value || resending.value) return
  resending.value = true
  confirmError.value = ''
  try {
    const response = await axios.post('/auth/resend-confirmation', { email: email.value })
    confirmationCode.value = response.data.confirmation_code
    confirmCode.value = response.data.confirmation_code
    startCountdown()
  } catch (error) {
    confirmError.value = 'Ошибка генерации кода. Попробуйте позже.'
  } finally {
    resending.value = false
  }
}

onUnmounted(() => {
  if (countdownInterval) clearInterval(countdownInterval)
})
</script>

<style scoped>
.success-message {
  background: #1a3a2a;
  color: #00ff88;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 20px;
  text-align: center;
  border: 1px solid #00ff88;
  line-height: 1.6;
}

/* Password wrapper with toggle */
.password-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}
.password-wrapper input {
  padding-right: 48px;
}
.toggle-pass {
  position: absolute;
  right: 4px;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  cursor: pointer;
  font-size: 20px;
  padding: 8px;
  margin: 0;
  width: auto;
  line-height: 1;
  color: #fff;
}
.toggle-pass:hover {
  transform: translateY(-50%) scale(1.1);
  box-shadow: none;
}

/* Strength meter */
.strength-meter {
  margin: 8px 0 4px;
}
.strength-bar {
  height: 6px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
  overflow: hidden;
}
.strength-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.3s, background 0.3s;
}
.strength-fill.weak { background: #ff3333; }
.strength-fill.moderate { background: #ffdd00; }
.strength-fill.strong { background: #00ff88; }

.strength-label {
  display: block;
  font-size: 12px;
  margin-top: 2px;
  font-weight: 600;
}
.strength-label.weak { color: #ff3333; }
.strength-label.moderate { color: #ffdd00; }
.strength-label.strong { color: #00ff88; }

/* Criteria list */
.criteria-list {
  list-style: none;
  padding: 0;
  margin: 4px 0 12px;
  font-size: 12px;
}
.criteria-list li {
  padding: 2px 0 2px 18px;
  position: relative;
  color: rgba(255, 255, 255, 0.5);
  transition: color 0.2s;
}
.criteria-list li::before {
  content: '✗';
  position: absolute;
  left: 0;
  color: #ff3333;
  font-weight: bold;
}
.criteria-list li.true {
  color: #00ff88;
}
.criteria-list li.true::before {
  content: '✓';
  color: #00ff88;
}

/* Code confirmation step */
.confirm-step {
  text-align: center;
}
.code-display {
  margin: 20px 0;
}
.code-label {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 8px;
}
.code-value {
  font-size: 48px;
  font-weight: 900;
  letter-spacing: 12px;
  color: #00ff88;
  text-shadow: 0 0 20px #00ff88, 0 0 40px rgba(0, 255, 136, 0.5);
  font-family: 'Courier New', monospace;
  padding: 16px;
  background: rgba(0, 0, 0, 0.4);
  border-radius: 12px;
  border: 2px solid #00ff88;
  margin-bottom: 12px;
}
.code-hint {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.5);
}

.confirm-btn {
  width: 100%;
  padding: 14px;
  margin-top: 18px;
  background: linear-gradient(45deg, #00ff88, #33cc66);
  background-size: 200% 200%;
  animation: gradientShift 1.5s ease infinite;
  color: #000;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 18px;
  font-weight: 900;
  text-transform: uppercase;
  letter-spacing: 3px;
  transition: all 0.2s ease;
}
.confirm-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 0 40px #00ff88, 0 0 80px rgba(0, 255, 136, 0.4);
}
.confirm-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}

.resend-btn {
  display: block;
  width: 100%;
  margin-top: 12px;
  padding: 10px;
  background: #ffd700;
  color: #000;
  border: none;
  border-radius: 8px;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.3s;
}
.resend-btn:hover:not(.disabled):not(:disabled) {
  background: #ffed4a;
  transform: scale(1.02);
}
.resend-btn.disabled {
  background: #666;
  color: #999;
  cursor: not-allowed;
}
.resend-btn:disabled {
  opacity: 0.7;
  cursor: wait;
}
</style>
