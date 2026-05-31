<template>
  <div class="home">
    <el-card class="home-card">
      <h1>AlphaPulse - 股票量化分析平台</h1>
      <p class="subtitle">输入股票代码，开始查看 K 线与回测结果</p>

      <div class="search-section">
        <stock-selector v-model="symbol" @select="handleSelect" />
        <el-button
          type="primary"
          class="search-button"
          :disabled="!symbol"
          @click="goToDetail"
        >
          查看股票详情
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import StockSelector from '../components/StockSelector.vue'

const router = useRouter()
const symbol = ref('')

const handleSelect = (item) => {
  symbol.value = item.value
}

const goToDetail = () => {
  if (!symbol.value) return
  router.push({ name: 'StockDetail', params: { symbol: symbol.value } })
}
</script>

<style scoped>
.home {
  padding: 2rem;
  display: flex;
  justify-content: center;
}

.home-card {
  max-width: 720px;
  width: 100%;
}

.subtitle {
  margin-top: 0.5rem;
  color: #666;
}

.search-section {
  margin-top: 2rem;
  display: flex;
  gap: 1rem;
  align-items: center;
}

.search-button {
  white-space: nowrap;
}
</style>
