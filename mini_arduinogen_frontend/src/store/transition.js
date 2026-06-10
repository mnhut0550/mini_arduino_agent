import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'

// Thứ tự luồng auth: số càng lớn càng "tiến sâu" vào trong.
// ⚠️ Đổi path cho khớp router thật của bạn (nhất là verify-otp).
const ROUTE_ORDER = {
  '/': 0,            // Login
  '/register': 1,
  '/fgpassword': 1,  // Forgot password
  '/verify-otp': 2,  // VerifyOTP
}

export function transition() {
  const route = useRoute()
  const transitionName = ref('')

  watch(
    () => route.path,
    (toPath, fromPath) => {
      const inFlow = (p) => p in ROUTE_ORDER

      // Chỉ trượt khi cả 2 trang đều thuộc luồng auth.
      // Đi ra/vào ngoài luồng (vd: dashboard) thì không animate.
      if (!inFlow(toPath) || !inFlow(fromPath)) {
        transitionName.value = ''
        return
      }

      const to = ROUTE_ORDER[toPath]
      const from = ROUTE_ORDER[fromPath]

      // tiến tới (login → register/forgot → verify) vs lùi lại
      transitionName.value = to >= from ? 'slide-back':'slide-forward'
    }
  )

  return { transitionName }
}