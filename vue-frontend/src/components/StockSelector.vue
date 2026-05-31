<template>
  <div class="stock-selector">
    <el-autocomplete
      v-model="inputValue"
      :fetch-suggestions="querySearch"
      placeholder="请输入股票代码"
      @select="handleSelect"
    />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:modelValue', 'select'])

const inputValue = ref(props.modelValue || '')

// 简单的本地股票代码示例列表，可根据需要扩展或改为后端搜索
const STOCK_OPTIONS = [
  { value: '000001', name: '平安银行' },
  { value: '600000', name: '浦发银行' },
  { value: '600519', name: '贵州茅台' },
  { value: '000300', name: '沪深300指数' }
]

const querySearch = (queryString, cb) => {
  const results = queryString
    ? STOCK_OPTIONS.filter((item) =>
        item.value.includes(queryString) || item.name.includes(queryString)
      )
    : STOCK_OPTIONS

  cb(
    results.map((item) => ({
      value: item.value,
      label: `${item.value} ${item.name}`
    }))
  )
}

const handleSelect = (item) => {
  emit('update:modelValue', item.value)
  emit('select', item)
}

// 双向绑定支持
watch(
  () => props.modelValue,
  (val) => {
    if (val !== inputValue.value) {
      inputValue.value = val || ''
    }
  }
)

watch(inputValue, (val) => {
  emit('update:modelValue', val)
})
</script>

<style scoped>
.stock-selector {
  width: 100%;
}
</style>
