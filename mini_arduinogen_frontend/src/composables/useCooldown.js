import { ref, onUnmounted } from 'vue'

// Đếm ngược dùng chung cho nút "Send OTP" / "Resend".
// Mỗi component gọi useCooldown() có 1 bộ đếm riêng (không dùng chung state).
export function useCooldown() {
  const cooldown = ref(0)
  let cooldownInterval = null

  const startCooldown = (seconds = 30) => {
    cooldown.value = seconds
    clearInterval(cooldownInterval)
    cooldownInterval = setInterval(() => {
      if (cooldown.value > 0) cooldown.value--
      else clearInterval(cooldownInterval)
    }, 1000)
  }

  const stopCooldown = () => {
    clearInterval(cooldownInterval)
    cooldown.value = 0
  }

  // Dọn timer khi component bị huỷ → tránh rò rỉ / chạy ngầm
  onUnmounted(() => clearInterval(cooldownInterval))

  return { cooldown, startCooldown, stopCooldown }
}
