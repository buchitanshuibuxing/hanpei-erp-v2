<template>
  <div style="min-height: 100vh; display: flex; align-items: center; justify-content: center">
    <div class="card" style="width: 360px">
      <div class="logo" style="border: none; padding: 0 0 18px">
        <img v-if="brand.logo" :src="brand.logo" class="logomark" style="object-fit: contain" />
        <div v-else class="logomark">H</div>
        <div>
          <div class="name">{{ brand.name }}</div>
          <div class="sub">{{ brand.sub }}</div>
        </div>
      </div>
      <div class="field" style="margin-bottom: 10px">
        <label>用户名</label>
        <input v-model="username" placeholder="用户名" />
      </div>
      <div class="field" style="margin-bottom: 16px">
        <label>密码</label>
        <input v-model="password" type="password" placeholder="密码" @keyup.enter="doLogin" />
      </div>
      <button class="btn primary" style="width: 100%; justify-content: center" @click="doLogin">登 录</button>
      <div class="hint">初始账号：admin / admin123（登录后请修改密码）</div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { toast } from '../ui'

const router = useRouter()
const username = ref('admin')
const brand = reactive({ name: 'Hanpei ERP', sub: '汽配外贸管理系统', logo: '' })
onMounted(async () => {
  try {
    const b = await api.sysBrand()
    brand.name = b.brand_name
    brand.sub = b.brand_sub
    if (b.has_logo) brand.logo = URL.createObjectURL(await api.sysBrandLogo())
  } catch {
    /* 默认 */
  }
})
const password = ref('')

async function doLogin() {
  if (!username.value || !password.value) {
    toast('请输入用户名和密码')
    return
  }
  try {
    const res = await api.login(username.value, password.value)
    localStorage.setItem('token', res.access_token)
    localStorage.setItem('user', JSON.stringify(res.user))
    router.push('/dashboard')
  } catch (e) {
    toast(e.message)
  }
}
</script>
