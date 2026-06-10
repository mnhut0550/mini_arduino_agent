<template>
  <section class="auth-stage stage-right-img">
    <transition name="bg-fade">
      <img class="auth-bg" :src="bg" :key="bg" alt="" />
    </transition>
    <DarkModeToggle />

    <div class="auth-card card-left" :class="{ dark: isDarkMode }">
      <!-- Thanh tiến trình 2 bước -->
      <div class="stepper">
        <span class="dot" :class="{ active: step >= 1, done: step > 1 }">1</span>
        <span class="bar" :class="{ fill: step > 1 }"></span>
        <span class="dot" :class="{ active: step >= 2 }">2</span>
      </div>

      <h2 class="auth-title">Reset password</h2>
      <p class="auth-sub">
        {{ step === 1 ? 'Enter your email to receive a verification code' : 'Enter the code we sent to your email' }}
      </p>

      <form class="auth-form" @submit.prevent>
        <!-- Email: luôn hiện. Bước 2 thì khoá + cho sửa lại -->
        <div class="auth-field">
          <input
            v-model.trim="email"
            :disabled="step === 2"
            class="auth-input"
            :class="{ locked: step === 2 }"
            type="email"
            placeholder="Email"
            aria-label="Email"
          />
          <button v-if="step === 2" type="button" class="field-edit" @click="step = 1">Edit</button>
        </div>

        <!-- Bước 2: lộ thêm OTP + mật khẩu mới (cùng 1 card, trượt mượt) -->
        <transition name="reveal">
          <div v-if="step === 2" class="reveal-block">
            <input v-model.trim="otp" class="auth-input" type="text" placeholder="Verification code" aria-label="OTP" />
            <input v-model.trim="newPassword" class="auth-input" type="password" placeholder="New password" aria-label="New password" />
            <button type="button" class="resend" :disabled="cooldown > 0 || loadingSend" @click="sendOTP">
              {{ cooldown > 0 ? `Resend code in ${cooldown}s` : 'Resend code' }}
            </button>
          </div>
        </transition>

        <!-- Nút chính: đổi theo bước -->
        <button
          v-if="step === 1"
          type="button"
          class="auth-btn"
          :disabled="loadingSend || !email.includes('@') || cooldown > 0"
          @click="sendOTP"
        >
          <span v-if="!loadingSend">Send code</span>
          <span v-else class="auth-loader"></span>
        </button>
        <button
          v-else
          type="button"
          class="auth-btn"
          :disabled="loadingReset || otp.length < 4 || newPassword.length < 6"
          @click="resetPassword"
        >
          <span v-if="!loadingReset">Reset password</span>
          <span v-else class="auth-loader"></span>
        </button>
      </form>

      <div class="auth-meta">
        <RouterLink to="/" class="auth-link">← Back to login</RouterLink>
      </div>
    </div>
  </section>
</template>

<script setup>
import { useForgotPassword } from '../composables/useForgotPassword'
import { useDarkMode } from '../composables/useDarkMode'
import DarkModeToggle from '../components/DarkModeToggle.vue'
import { computed } from 'vue'
import forgotBgLight from '../assets/forgot-bg-light.png'
import forgotBgDark from '../assets/forgot-bg-dark.png'

const { isDarkMode } = useDarkMode()
const bg = computed(() => (isDarkMode.value ? forgotBgDark : forgotBgLight))

const {
  step, email, otp, newPassword,
  loadingSend, loadingReset, cooldown,
  sendOTP, resetPassword,
} = useForgotPassword()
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
  width: min(24rem, calc(100% - 3rem));
  margin-left: 8vw;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-radius: 1.4rem;
  padding: 2.25rem 2rem;
  box-shadow: 0 25px 55px rgba(20, 16, 60, 0.4);
  animation: cardIn 0.6s 0.1s ease both;
}
.auth-card.dark { background: rgba(31, 36, 48, 0.96); color: #e7e9ee; }
@keyframes cardIn { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: translateY(0); } }

/* Stepper */
.stepper { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1.25rem; }
.dot {
  width: 1.7rem; height: 1.7rem; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 0.8rem; font-weight: 700;
  background: #e7e8f2; color: #9aa0b4;
  transition: all 0.3s ease;
}
.dot.active { background: linear-gradient(135deg, #6d5bf6, #4f8df9); color: #fff; }
.dot.done { background: #22c55e; color: #fff; }
.bar { flex: 1; height: 3px; border-radius: 3px; background: #e7e8f2; transition: background 0.3s ease; }
.bar.fill { background: #22c55e; }

.auth-title { font-family: 'Poppins', sans-serif; font-size: 1.6rem; font-weight: 700; color: #2b2d6e; }
.auth-card.dark .auth-title { color: #fff; }
.auth-sub { font-size: 0.85rem; color: #8b8fa3; margin-top: 0.25rem; min-height: 2.4em; }

.auth-form { display: flex; flex-direction: column; gap: 0.8rem; margin-top: 1rem; }

.auth-field { position: relative; }
.auth-input {
  width: 100%; padding: 0.72rem 1rem; border-radius: 0.85rem;
  border: 1px solid #e2e4ee; background: #f7f8fc; font-size: 0.9rem; color: #2b2d3a;
  outline: none; transition: border-color 0.2s, box-shadow 0.2s, opacity 0.2s;
}
.auth-input:focus { border-color: #6d5bf6; box-shadow: 0 0 0 3px rgba(109, 91, 246, 0.18); }
.auth-input.locked { opacity: 0.7; background: #eef0f7; }
.auth-card.dark .auth-input { background: #2a3040; border-color: #3a4253; color: #e7e9ee; }

.field-edit {
  position: absolute; top: 50%; right: 0.75rem; transform: translateY(-50%);
  background: none; border: none; color: #6d5bf6; font-size: 0.78rem; font-weight: 600; cursor: pointer;
}

/* Khối lộ ra ở bước 2 */
.reveal-block { display: flex; flex-direction: column; gap: 0.8rem; }
.reveal-enter-active, .reveal-leave-active { transition: all 0.3s ease; overflow: hidden; }
.reveal-enter-from, .reveal-leave-to { opacity: 0; max-height: 0; transform: translateY(-6px); }
.reveal-enter-to, .reveal-leave-from { opacity: 1; max-height: 260px; }

.resend {
  align-self: flex-start; background: none; border: none; padding: 0;
  color: #6d5bf6; font-size: 0.8rem; font-weight: 600; cursor: pointer;
}
.resend:disabled { color: #b6b9cc; cursor: not-allowed; }

.auth-btn {
  margin-top: 0.4rem; padding: 0.8rem; border-radius: 0.85rem; border: none;
  font-weight: 600; color: #fff;
  background: linear-gradient(135deg, #6d5bf6, #4f8df9);
  cursor: pointer; display: flex; justify-content: center; align-items: center;
  transition: transform 0.2s, box-shadow 0.2s, opacity 0.2s;
}
.auth-btn:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 10px 24px rgba(79, 92, 240, 0.4); }
.auth-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.auth-loader { width: 18px; height: 18px; border: 2px solid transparent; border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.auth-meta { margin-top: 1.4rem; font-size: 0.82rem; }
.auth-link { color: #6d5bf6; text-decoration: none; }
.auth-link:hover { text-decoration: underline; }

.bg-fade-enter-active, .bg-fade-leave-active { transition: opacity 0.5s ease; }
.bg-fade-enter-from, .bg-fade-leave-to { opacity: 0; }
.bg-fade-leave-active { position: absolute; }  /* để 2 ảnh chồng lúc đổi */

@media (max-width: 767px) {
  .stage-right-img { justify-content: center; }
  .auth-card { margin-left: 0; }
}
</style>