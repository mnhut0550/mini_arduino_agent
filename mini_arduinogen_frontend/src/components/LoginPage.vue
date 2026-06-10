<template>
  <section class="login-stage">
    <!-- Ảnh nền full màn (illustration bên trái, trống bên phải) -->
    <transition name="bg-fade">
      <img class="login-bg" :src="bg" :key="bg" alt="" />
    </transition>

    <DarkModeToggle />

    <!-- Form card floating bên PHẢI -->
    <div class="login-card" :class="{ dark: isDarkMode }">
      <h2 class="login-title">Welcome back</h2>
      <p class="login-sub">Sign in to continue to your workspace</p>

      <form @submit.prevent="handleLogin" class="login-form">
        <input
          v-model.trim="username"
          :disabled="loading"
          class="login-input"
          type="text"
          placeholder="Username"
          required
          aria-label="Username"
        />

        <div class="login-input-wrap">
          <input
            v-model.trim="password"
            :type="showPassword ? 'text' : 'password'"
            :disabled="loading"
            class="login-input"
            placeholder="Password"
            required
            minlength="6"
            aria-label="Password"
          />
          <svg
            @click="togglePassword"
            class="login-eye"
            xmlns="http://www.w3.org/2000/svg"
            width="18" height="18" fill="currentColor" viewBox="0 0 16 16"
            role="button" :aria-pressed="showPassword" title="Show/Hide password"
          >
            <path d="M16 8s-3-5.5-8-5.5S0 8 0 8s3 5.5 8 5.5S16 8 16 8zM1.173 8a13.133 13.133 0 0 1 1.66-2.043C4.12 4.668 5.88 3.5 8 3.5c2.12 0 3.879 1.168 5.168 2.457A13.133 13.133 0 0 1 14.828 8c-.058.087-.122.183-.195.288-.335.48-.83 1.12-1.465 1.755C11.879 11.332 10.119 12.5 8 12.5c-2.12 0-3.879-1.168-5.168-2.457A13.134 13.134 0 0 1 1.172 8z" />
            <path d="M8 5.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM4.5 8a3.5 3.5 0 1 1 7 0 3.5 3.5 0 0 1-7 0z" />
          </svg>
        </div>

        <button type="submit" class="login-btn" :disabled="loading">
          <span v-if="!loading">Login</span>
          <span v-else class="login-loader"></span>
        </button>
      </form>

      <div class="login-meta">
        <a href="/fgpassword">Forgot password?</a>
        <button @click="goRegister" class="login-register">Create account</button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useLogin } from '../composables/useLogin'
import { useDarkMode } from '../composables/useDarkMode'
import DarkModeToggle from '../components/DarkModeToggle.vue'
import { computed } from 'vue'
import loginBgLight from '../assets/login-bg-light.png'
import loginBgDark from '../assets/login-bg-dark.png'

const { isDarkMode } = useDarkMode()

const bg = computed(() => (isDarkMode.value ? loginBgDark : loginBgLight))
const {
  username,
  password,
  showPassword,
  loading,
  togglePassword,
  handleLogin,
  goRegister,
} = useLogin()
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=DM+Sans:wght@400;500&display=swap');

.login-stage {
  position: relative;
  min-height: 100vh;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-end;   /* form dồn về bên phải */
  overflow: hidden;
  font-family: 'DM Sans', sans-serif;
}

/* Ảnh nền phủ toàn màn, giữ illustration bên trái */
.login-bg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: left center;
}

/* Form card floating bên phải, đè lên khoảng gradient trống */
.login-card {
  position: relative;
  z-index: 10;
  margin-right: 8vw;
  width: min(24rem, calc(100% - 3rem));
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-radius: 1.4rem;
  padding: 2.25rem 2rem;
  box-shadow: 0 25px 55px rgba(20, 16, 60, 0.4);
  animation: cardIn 0.6s 0.1s ease both;
}
.login-card.dark { background: rgba(31, 36, 48, 0.96); color: #e7e9ee; }
@keyframes cardIn { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }

.login-title { font-family: 'Poppins', sans-serif; font-size: 1.6rem; font-weight: 700; color: #2b2d6e; }
.login-card.dark .login-title { color: #fff; }
.login-sub { font-size: 0.85rem; color: #8b8fa3; margin-top: 0.25rem; }

.login-form { display: flex; flex-direction: column; gap: 0.9rem; margin-top: 1.6rem; }

.login-input-wrap { position: relative; }
.login-input {
  width: 100%;
  padding: 0.75rem 1rem;
  border-radius: 0.85rem;
  border: 1px solid #e2e4ee;
  background: #f7f8fc;
  font-size: 0.9rem;
  color: #2b2d3a;
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.login-input:focus { border-color: #6d5bf6; box-shadow: 0 0 0 3px rgba(109, 91, 246, 0.18); }
.login-card.dark .login-input { background: #2a3040; border-color: #3a4253; color: #e7e9ee; }

.login-eye { position: absolute; top: 50%; right: 0.9rem; transform: translateY(-50%); color: #9aa0b4; cursor: pointer; transition: color 0.2s; }
.login-eye:hover { color: #6d5bf6; }

.login-btn {
  margin-top: 0.5rem; padding: 0.8rem; border-radius: 0.85rem; border: none;
  font-weight: 600; color: #fff;
  background: linear-gradient(135deg, #6d5bf6, #4f8df9);
  cursor: pointer; display: flex; justify-content: center; align-items: center;
  transition: transform 0.2s, box-shadow 0.2s, opacity 0.2s;
}
.login-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(79, 92, 240, 0.4); }
.login-btn:disabled { opacity: 0.6; cursor: not-allowed; }

.login-loader { width: 18px; height: 18px; border: 2px solid transparent; border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.login-meta { margin-top: 1.5rem; display: flex; justify-content: space-between; align-items: center; font-size: 0.82rem; }
.login-meta a { color: #6d5bf6; text-decoration: none; }
.login-meta a:hover { text-decoration: underline; }
.login-register { background: none; border: 1px solid #e2e4ee; border-radius: 0.7rem; padding: 0.45rem 0.9rem; color: #2b2d6e; cursor: pointer; transition: background 0.2s; }
.login-register:hover { background: #f1f2fb; }
.login-card.dark .login-register { border-color: #3a4253; color: #cfd3e0; }

.bg-fade-enter-active, .bg-fade-leave-active { transition: opacity 0.5s ease; }
.bg-fade-enter-from, .bg-fade-leave-to { opacity: 0; }
.bg-fade-leave-active { position: absolute; }  /* để 2 ảnh chồng lúc đổi */

/* Màn nhỏ: form vào giữa */
@media (max-width: 767px) {
  .login-stage { justify-content: center; }
  .login-card { margin-right: 0; }
}
</style>