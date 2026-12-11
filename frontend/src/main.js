import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles.css'
import './styles-a11y.css'   // UI 优化层（可注释整行回滚到原版式）
import Pager from './components/Pager.vue'

const app = createApp(App)
app.component('Pager', Pager)
app.use(router).mount('#app')

// PWA：注册 Service Worker（移动弱网缓存）
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {})
  })
}
