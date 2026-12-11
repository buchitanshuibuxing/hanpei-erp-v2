<template>
  <div class="pager">
    <button class="btn sm" :disabled="page <= 1" @click="$emit('update:page', page - 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5 M11 18l-6-6 6-6"/></svg> 上一页</button>
    <span class="hint" style="margin: 0">第 {{ page }} / {{ totalPages }} 页 · 共 {{ total }} 条</span>
    <button class="btn sm" :disabled="page >= totalPages" @click="$emit('update:page', page + 1)">下一页 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({
  total: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  size: { type: Number, default: 10 }
})
defineEmits(['update:page'])
const totalPages = computed(() => Math.max(1, Math.ceil(props.total / props.size)))
</script>

<style scoped>
.pager {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
}
</style>
