import { createApp } from 'vue'
import App from './App.vue'
import './style.css'
import router from './router'
import Toast from "vue-toastification"
import "vue-toastification/dist/index.css"
import { createPinia } from 'pinia'

const app = createApp(App)
app.use(router)
app.use(Toast)
app.use(createPinia())
app.mount('#app')

