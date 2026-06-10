<template>
  <section class="auth-stage stage-right-img">
    <!-- Ảnh nền full, đổi theo dark mode -->
    <transition name="bg-fade">
      <img class="auth-bg" :src="bg" :key="bg" alt="" />
    </transition>

    <DarkModeToggle />

    <!-- Form card floating bên TRÁI -->
    <div class="auth-card card-left" :class="{ dark: isDarkMode }">
      <div class="verify-icon">✉</div>

      <h2 class="auth-title">Verify your email</h2>
      <p class="auth-sub">
        We sent a code to <b>{{ email || 'your email' }}</b>
      </p>

      <form class="auth-form" @submit.prevent="verifyOtp">
        <input
          v-model.trim="otp"
          class="auth-input otp-input"
          type="text"
          inputmode="numeric"
          placeholder="••••••"
          required
          aria-label="Verification code"
        />

        <button type="submit" class="auth-btn" :disabled="loadingVerify || !otp">
          <span v-if="!loadingVerify">Verify</span>
          <span v-else class="auth-loader"></span>
        </button>
      </form>

      <p class="resend-line">
        Didn't get the code?
        <button type="button" class="resend" :disabled="cooldown > 0" @click="resendOtp">
          {{ cooldown > 0 ? `Resend in ${cooldown}s` : 'Resend' }}
        </button>
      </p>

      <div class="auth-meta">
        <RouterLink to="/" class="auth-link">← Back to login</RouterLink>
      </div>
    </div>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { useVerifyOtp } from '../composables/useVerifyOtp'
import { useDarkMode } from '../composables/useDarkMode'
import DarkModeToggle from '../components/DarkModeToggle.vue'

import verifyBgLight from '../assets/verify-bg-light.png'
import verifyBgDark from '../assets/verify-bg-dark.png'

const { isDarkMode } = useDarkMode()
const bg = computed(() => (isDarkMode.value ? verifyBgDark : verifyBgLight))

const {
  email,
  otp,
  loadingVerify,
  cooldown,
  verifyOtp,
  resendOtp,
} = useVerifyOtp()
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=DM+Sans:wght@400;500&display=swap');

.auth-stage {
  position: relative; min-height: 100vh; width: 100%;
  display: flex; align-items: center; overflow: hidden;
  font-family: 'DM Sans', sans-serif;
}
.stage-right-img { justify-content: flex-start; }

.auth-bg {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: cover; object-position: right center;
}

.auth-card {
  position: relative; z-index: 10;
  width: min(23rem, calc(100% - 3rem));
  margin-left: 8vw;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-radius: 1.4rem;
  padding: 2.25rem 2rem;
  box-shadow: 0 25px 55px rgba(20, 16, 60, 0.4);
  text-align: center;
  animation: cardIn 0.6s 0.1s ease both;
}
.auth-card.dark { background: rgba(31, 36, 48, 0.96); color: #e7e9ee; }
@keyframes cardIn { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }

.verify-icon {
  width: 3.2rem; height: 3.2rem; margin: 0 auto 0.75rem;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.4rem;
  border-radius: 1rem;
  background: linear-gradient(135deg, #6d5bf6, #4f8df9);
  color: #fff;
}

.auth-title { font-family: 'Poppins', sans-serif; font-size: 1.5rem; font-weight: 700; color: #2b2d6e; }
.auth-card.dark .auth-title { color: #fff; }
.auth-sub { font-size: 0.85rem; color: #8b8fa3; margin-top: 0.25rem; }

.auth-form { display: flex; flex-direction: column; gap: 0.9rem; margin-top: 1.5rem; }

.auth-input {
  width: 100%; padding: 0.72rem 1rem; border-radius: 0.85rem;
  border: 1px solid #e2e4ee; background: #f7f8fc; font-size: 0.9rem; color: #2b2d3a;
  outline: none; transition: border-color 0.2s, box-shadow 0.2s;
}
.auth-input:focus { border-color: #6d5bf6; box-shadow: 0 0 0 3px rgba(109, 91, 246, 0.18); }
.auth-card.dark .auth-input { background: #2a3040; border-color: #3a4253; color: #e7e9ee; }

.otp-input { text-align: center; letter-spacing: 0.5em; font-size: 1.2rem; font-weight: 600; padding-left: 0.5em; }

.auth-btn {
  padding: 0.8rem; border-radius: 0.85rem; border: none;
  font-weight: 600; color: #fff;
  background: linear-gradient(135deg, #6d5bf6, #4f8df9);
  cursor: pointer; display: flex; justify-content: center; align-items: center;
  transition: transform 0.2s, box-shadow 0.2s, opacity 0.2s;
}
.auth-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(79, 92, 240, 0.4); }
.auth-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.auth-loader { width: 18px; height: 18px; border: 2px solid transparent; border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.resend-line { margin-top: 1.1rem; font-size: 0.8rem; color: #8b8fa3; }
.resend { background: none; border: none; padding: 0; color: #6d5bf6; font-weight: 600; cursor: pointer; }
.resend:disabled { color: #b6b9cc; cursor: not-allowed; }

.auth-meta { margin-top: 1rem; font-size: 0.82rem; }
.auth-link { color: #6d5bf6; text-decoration: none; }
.auth-link:hover { text-decoration: underline; }

.bg-fade-enter-active, .bg-fade-leave-active { transition: opacity 0.5s ease; }
.bg-fade-enter-from, .bg-fade-leave-to { opacity: 0; }
.bg-fade-leave-active { position: absolute; }

@media (max-width: 767px) {
  .stage-right-img { justify-content: center; }
  .auth-card { margin-left: 0; }
}
</style>