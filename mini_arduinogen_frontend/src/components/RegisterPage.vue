<template>
  <section class="auth-stage stage-right-img">
    <!-- Ảnh nền full (illustration bên phải) -->

    <transition name="bg-fade">
      <img class="auth-bg" :src="bg" :key="bg" alt="" />
    </transition>

    <DarkModeToggle />

    <!-- Form card floating bên TRÁI -->
    <div class="auth-card card-left" :class="{ dark: isDarkMode }">
      <h2 class="auth-title">Create account</h2>
      <p class="auth-sub">Join and start building your projects</p>

      <form @submit.prevent="registerUser" class="auth-form">
        <!-- Username -->
        <div class="auth-field">
          <input
            v-model.trim="username"
            class="auth-input"
            :class="statusClass(usernameAvailable)"
            type="text"
            placeholder="Username"
            @input="resetField('username')"
            @blur="checkUsername"
            aria-label="Username"
          />
          <span v-if="usernameAvailable === true" class="auth-status ok">✓</span>
          <span v-else-if="usernameAvailable === false" class="auth-status bad">✕</span>
        </div>

        <!-- Email -->
        <div class="auth-field">
          <input
            v-model.trim="email"
            class="auth-input"
            :class="statusClass(emailAvailable)"
            type="email"
            placeholder="Email"
            @input="resetField('email')"
            @blur="checkEmail"
            aria-label="Email"
          />
          <span v-if="emailAvailable === true" class="auth-status ok">✓</span>
          <span v-else-if="emailAvailable === false" class="auth-status bad">✕</span>
        </div>

        <!-- Password -->
        <div class="auth-field">
          <input
            v-model.trim="password"
            class="auth-input"
            :class="statusClass(passwordValid)"
            :type="showPassword ? 'text' : 'password'"
            placeholder="Password"
            @input="resetField('password')"
            @blur="checkPassword"
            aria-label="Password"
          />
          <svg @click="togglePassword" class="auth-eye" xmlns="http://www.w3.org/2000/svg"
               width="18" height="18" fill="currentColor" viewBox="0 0 16 16" role="button" title="Show/Hide">
            <path d="M16 8s-3-5.5-8-5.5S0 8 0 8s3 5.5 8 5.5S16 8 16 8zM1.173 8a13.133 13.133 0 0 1 1.66-2.043C4.12 4.668 5.88 3.5 8 3.5c2.12 0 3.879 1.168 5.168 2.457A13.133 13.133 0 0 1 14.828 8c-.058.087-.122.183-.195.288-.335.48-.83 1.12-1.465 1.755C11.879 11.332 10.119 12.5 8 12.5c-2.12 0-3.879-1.168-5.168-2.457A13.134 13.134 0 0 1 1.172 8z" />
            <path d="M8 5.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM4.5 8a3.5 3.5 0 1 1 7 0 3.5 3.5 0 0 1-7 0z" />
          </svg>
        </div>

        <!-- Confirm Password -->
        <div class="auth-field">
          <input
            v-model.trim="confirmPassword"
            class="auth-input"
            :class="statusClass(passwordsMatch)"
            :type="showConfirmPassword ? 'text' : 'password'"
            placeholder="Confirm Password"
            @input="checkPasswordMatch"
            aria-label="Confirm password"
          />
          <svg @click="toggleConfirmPassword" class="auth-eye" xmlns="http://www.w3.org/2000/svg"
               width="18" height="18" fill="currentColor" viewBox="0 0 16 16" role="button" title="Show/Hide">
            <path d="M16 8s-3-5.5-8-5.5S0 8 0 8s3 5.5 8 5.5S16 8 16 8zM1.173 8a13.133 13.133 0 0 1 1.66-2.043C4.12 4.668 5.88 3.5 8 3.5c2.12 0 3.879 1.168 5.168 2.457A13.133 13.133 0 0 1 14.828 8c-.058.087-.122.183-.195.288-.335.48-.83 1.12-1.465 1.755C11.879 11.332 10.119 12.5 8 12.5c-2.12 0-3.879-1.168-5.168-2.457A13.134 13.134 0 0 1 1.172 8z" />
            <path d="M8 5.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM4.5 8a3.5 3.5 0 1 1 7 0 3.5 3.5 0 0 1-7 0z" />
          </svg>
        </div>

        <!-- Invite code (tuỳ chọn) -->
        <input
          v-model.trim="manualInviteCode"
          class="auth-input"
          type="text"
          placeholder="Invite code (optional)"
          aria-label="Invite code"
        />

        <button type="submit" class="auth-btn" :disabled="!formValid">
          Register
        </button>
      </form>

      <div class="auth-meta">
        <span>Already have an account?</span>
        <RouterLink to="/" class="auth-link-btn">Login</RouterLink>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useRegister } from '../composables/useRegister'
import { useDarkMode } from '../composables/useDarkMode'
import DarkModeToggle from '../components/DarkModeToggle.vue'
import { computed } from 'vue'
import registerBgLight from '../assets/register-bg-light.png'
import registerBgDark from '../assets/register-bg-dark.png'

const { isDarkMode } = useDarkMode()

const bg = computed(() => (isDarkMode.value ? registerBgDark : registerBgLight))

const {
  username, email, password, confirmPassword, manualInviteCode,
  usernameAvailable, emailAvailable, passwordValid, passwordsMatch, formValid,
  showPassword, showConfirmPassword,
  togglePassword, toggleConfirmPassword, checkPasswordMatch, resetField,
  checkUsername, checkEmail, checkPassword, registerUser,
} = useRegister()

// Đổi viền theo trạng thái: null = thường, true = xanh, false = đỏ
const statusClass = (state) =>
  state === true ? 'is-ok' : state === false ? 'is-bad' : ''
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=DM+Sans:wght@400;500&display=swap');

.auth-stage {
  position: relative;
  min-height: 100vh;
  width: 100%;
  display: flex;
  align-items: center;
  overflow: hidden;
  font-family: 'DM Sans', sans-serif;
}
.stage-right-img { justify-content: flex-start; }   /* form bên trái */

.auth-bg {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: cover; object-position: right center;  /* giữ illustration bên phải */
}

.auth-card {
  position: relative;
  z-index: 10;
  width: min(24rem, calc(100% - 3rem));
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-radius: 1.4rem;
  padding: 2.25rem 2rem;
  box-shadow: 0 25px 55px rgba(20, 16, 60, 0.4);
  animation: cardIn 0.6s 0.1s ease both;
}
.card-left { margin-left: 8vw; }
.auth-card.dark { background: rgba(31, 36, 48, 0.96); color: #e7e9ee; }
@keyframes cardIn { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }

.auth-title { font-family: 'Poppins', sans-serif; font-size: 1.6rem; font-weight: 700; color: #2b2d6e; }
.auth-card.dark .auth-title { color: #fff; }
.auth-sub { font-size: 0.85rem; color: #8b8fa3; margin-top: 0.25rem; }

.auth-form { display: flex; flex-direction: column; gap: 0.8rem; margin-top: 1.4rem; }

.auth-field { position: relative; }
.auth-input {
  width: 100%;
  padding: 0.7rem 1rem;
  border-radius: 0.85rem;
  border: 1px solid #e2e4ee;
  background: #f7f8fc;
  font-size: 0.9rem;
  color: #2b2d3a;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.auth-input:focus { border-color: #6d5bf6; box-shadow: 0 0 0 3px rgba(109, 91, 246, 0.18); }
.auth-input.is-ok { border-color: #22c55e; }
.auth-input.is-bad { border-color: #ef4444; }
.auth-card.dark .auth-input { background: #2a3040; border-color: #3a4253; color: #e7e9ee; }

.auth-status {
  position: absolute; top: 50%; right: 0.9rem; transform: translateY(-50%);
  font-size: 0.9rem; font-weight: 700;
}
.auth-status.ok { color: #22c55e; }
.auth-status.bad { color: #ef4444; }

.auth-eye {
  position: absolute; top: 50%; right: 0.9rem; transform: translateY(-50%);
  color: #9aa0b4; cursor: pointer; transition: color 0.2s;
}
.auth-eye:hover { color: #6d5bf6; }

.auth-btn {
  margin-top: 0.4rem; padding: 0.8rem; border-radius: 0.85rem; border: none;
  font-weight: 600; color: #fff;
  background: linear-gradient(135deg, #6d5bf6, #4f8df9);
  cursor: pointer; transition: transform 0.2s, box-shadow 0.2s, opacity 0.2s;
}
.auth-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(79, 92, 240, 0.4); }
.auth-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.auth-meta { margin-top: 1.4rem; display: flex; justify-content: space-between; align-items: center; font-size: 0.82rem; color: #8b8fa3; }
.auth-link-btn {
  border: 1px solid #e2e4ee; border-radius: 0.7rem; padding: 0.45rem 0.9rem;
  color: #2b2d6e; text-decoration: none; transition: background 0.2s;
}
.auth-link-btn:hover { background: #f1f2fb; }
.auth-card.dark .auth-link-btn { border-color: #3a4253; color: #cfd3e0; }

.bg-fade-enter-active, .bg-fade-leave-active { transition: opacity 0.5s ease; }
.bg-fade-enter-from, .bg-fade-leave-to { opacity: 0; }
.bg-fade-leave-active { position: absolute; }  /* để 2 ảnh chồng lúc đổi */

@media (max-width: 767px) {
  .stage-right-img { justify-content: center; }
  .card-left { margin-left: 0; }
}
</style>