import { ref, computed, watch, onMounted } from "vue"
import api from '../api/axios'
import { useRouter, useRoute } from "vue-router"
import { useToast } from "vue-toastification"

export function useRegister() {
    const router = useRouter()
    const route = useRoute()
    const toast = useToast()

    const username = ref("")
    const email = ref("")
    const password = ref("")
    const confirmPassword = ref("")
    const inviteCode = ref("") // Invite code từ URL
    const manualInviteCode = ref("") // Invite code nhập thủ công

    const usernameAvailable = ref(null)
    const emailAvailable = ref(null)
    const passwordValid = ref(null)
    const passwordsMatch = ref(null)

    const showPassword = ref(false)
    const showConfirmPassword = ref(false)

    const togglePassword = () => showPassword.value = !showPassword.value
    const toggleConfirmPassword = () => showConfirmPassword.value = !showConfirmPassword.value

    const checkPasswordMatch = () => {
    if (confirmPassword.value) {
        passwordsMatch.value = password.value === confirmPassword.value
    } else {
        passwordsMatch.value = null
    }
    }

    const formValid = computed(() =>
    usernameAvailable.value === true &&
    emailAvailable.value === true &&
    passwordValid.value === true &&
    passwordsMatch.value === true
    )

    const resetField = (field) => {
    if (field === "username" && username.value.length < 4) usernameAvailable.value = null
    if (field === "email" && !email.value.includes("@")) emailAvailable.value = null
    if (field === "password" && password.value.length < 6) {
        passwordValid.value = null
        checkPasswordMatch() // Kiểm tra lại password match khi password thay đổi
    }
    }

    const checkUsername = async () => {
    if (username.value.length <= 3) {
        toast.error("Username must be longer than 3 characters.", { timeout: 3000 })
        return
    }
    try {
        const res = await api.post(`/auth/check_availability`, { username: username.value })
        usernameAvailable.value = res.data.success
        if (!res.data.success) toast.error(res.data.message || "Username already exists ❌")
    } catch (err) {
        const data = err.response?.data
        if (data && data.success === false) {
        toast.error(data.message || "Username already exists ❌")
        usernameAvailable.value = false
        } else {
        toast.error("Unable to connect to the server.", { timeout: 3000 })
        }
    }
    }

    const checkEmail = async () => {
    if (!email.value.includes("@")) {
        toast.error("Invalid email format.", { timeout: 3000 })
        return
    }
    try {
        const res = await api.post(`/auth/check_availability`, { email: email.value })
        emailAvailable.value = res.data.success
        if (!res.data.success) {
        toast.error(res.data.message || "Email already exists ❌")
        }
    } catch (err) {
        const data = err.response?.data
        if (data && data.success === false) {
        toast.error(data.message || "Email already exists ❌")
        emailAvailable.value = false
        } else {
        toast.error("Unable to connect to the server.", { timeout: 3000 })
        }
    }
    }

    const checkPassword = () => {
    passwordValid.value = password.value.length >= 6
    if (!passwordValid.value) toast.error("Password must be at least 6 characters long.", { timeout: 3000 })
    }

    const registerUser = async () => {
    try {
        const payload = {
        username: username.value,
        email: email.value,
        password: password.value,
        }

        // Ưu tiên invite code từ URL, nếu không có thì lấy từ input thủ công
        const finalInviteCode = inviteCode.value || manualInviteCode.value.trim()
        
        if (finalInviteCode !== "") {
        payload.invite_code = finalInviteCode
        }

        const res = await api.post(`/auth/register`, payload)
        if (res.data.success) {
        toast.success("OTP code has been sent to your email!", { timeout: 3000 })
        router.push({ name: "VerifyOTP", query: { email: email.value } })
        } else {
        toast.error(res.data.message || "Registration failed.", { timeout: 3000 })
        }
    } catch {
        toast.error("Unable to connect to the server.", { timeout: 3000 })
    }
    }

    // Lấy invite code từ URL khi component được mount
    onMounted(() => {
    if (route.query.invite || route.query.inviteCode || route.query.code) {
        inviteCode.value = route.query.invite || route.query.inviteCode || route.query.code
        toast.success("Invite code detected! Welcome to join.", { timeout: 3000 })
    }
    })

    return {
        // state
        username,
        email,
        password,
        confirmPassword,
        inviteCode,     // Invite code từ URL
        manualInviteCode,       // Invite code nhập thủ công

        usernameAvailable,
        emailAvailable,
        passwordValid,
        passwordsMatch,
        formValid,

        showPassword,
        showConfirmPassword,

        // actions
        togglePassword,
        toggleConfirmPassword,
        checkPasswordMatch,
        resetField,

        checkUsername,
        checkEmail,
        checkPassword,
        registerUser


    }

}