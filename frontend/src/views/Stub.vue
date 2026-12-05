<template>
  <div class="card">
    <div class="stub-wrap">
      <div class="big">🚧</div>
      <h2>{{ info.title }}</h2>
      <p>
        该模块在本次原型中未展开，完整功能规划见《ERP系统规划方案.md》<b>{{ info.ref }}</b
        >。点击左侧核心页面可查看 MVP 主动线。
      </p>
      <button class="btn primary" @click="$router.push('/dashboard')">返回工作台</button>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const MAP = {
  crm: { title: 'CRM 线索与客户', ref: '方案 3.2 节' },
  purchase: { title: '采购管理', ref: '方案 3.5 节' },
  stock: { title: '库存管理', ref: '方案 3.6 节' },
  docs: { title: '单证管理', ref: '方案 3.8 节' },
  finance: { title: '财务管理', ref: '方案 3.9 节' },
  reports: { title: '报表看板', ref: '方案 3.10 节' },
  system: { title: '系统管理', ref: '方案 3.11 节' },
  growth: { title: '获客工具', ref: '方案 3.14 节' }
}

const route = useRoute()
const info = computed(() => MAP[route.params.key] || { title: '模块规划中', ref: '' })
</script>
