<template>
  <div class="stock-detail">
    <el-page-header @back="goBack" content="股票详情" />

    <div class="header">
      <div class="symbol-info">
        <h2>{{ symbol }}</h2>
        <p class="hint">展示最近一年的日线 K 线数据</p>
      </div>
      <stock-selector v-model="symbolInput" @select="handleSelect" />
      <el-button type="primary" @click="reloadPrices" :disabled="!symbolInput">
        重新加载
      </el-button>
    </div>

    <el-card class="chart-card" v-loading="loadingPrices">
      <k-line-chart :data="klineData" v-if="klineData.length" />
      <div v-else class="empty">暂无价格数据，请先通过数据采集脚本拉取行情。</div>
    </el-card>

    <el-card class="indicator-card" v-loading="loadingIndicator">
      <template #header>
        <div class="indicator-header">
          <span>技术指标</span>
          <el-select
            v-model="selectedIndicator"
            placeholder="选择技术指标"
            @change="loadIndicator"
            style="width: 200px"
          >
            <el-option label="RSI" value="RSI" />
            <el-option label="MACD" value="MACD" />
            <el-option label="SMA(20)" value="SMA" />
            <el-option label="EMA(20)" value="EMA" />
          </el-select>
        </div>
      </template>

      <div v-if="indicatorSummary">
        <p>最新值：{{ indicatorSummary.latestValue }}</p>
        <p v-if="indicatorSummary.extra">{{ indicatorSummary.extra }}</p>
      </div>
      <div v-else class="empty">请选择指标进行计算。</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import StockSelector from '../components/StockSelector.vue'
import KLineChart from '../components/KLineChart.vue'
import engineApi from '../api/engine'

const route = useRoute()
const router = useRouter()

const symbol = ref(route.params.symbol)
const symbolInput = ref(symbol.value || '')
const klineData = ref([])
const loadingPrices = ref(false)
const selectedIndicator = ref('')
const loadingIndicator = ref(false)
const indicatorResult = ref(null)

const goBack = () => {
  router.back()
}

const getDefaultDateRange = () => {
  const end = new Date()
  const start = new Date()
  start.setFullYear(end.getFullYear() - 1)

  const toDateString = (d) => d.toISOString().slice(0, 10)
  return {
    start: toDateString(start),
    end: toDateString(end)
  }
}

const loadPrices = async () => {
  if (!symbol.value) return

  loadingPrices.value = true
  try {
    const { start, end } = getDefaultDateRange()
    const res = await engineApi.getPrices(symbol.value, { start, end })
    if (res && res.data) {
      klineData.value = res.data.map((item) => ({
        date: item.date,
        open: item.open,
        high: item.high,
        low: item.low,
        close: item.close
      }))
    } else {
      klineData.value = []
    }
  } catch (error) {
    console.error('Load prices error:', error)
    ElMessage.error(error.response?.data?.detail || '加载价格数据失败')
    klineData.value = []
  } finally {
    loadingPrices.value = false
  }
}

const reloadPrices = () => {
  if (!symbolInput.value) return
  symbol.value = symbolInput.value
  router.replace({ name: 'StockDetail', params: { symbol: symbol.value } })
  loadPrices()
  // 重置指标
  selectedIndicator.value = ''
  indicatorResult.value = null
}

const handleSelect = (item) => {
  symbolInput.value = item.value
}

const loadIndicator = async () => {
  if (!symbol.value || !selectedIndicator.value) return

  loadingIndicator.value = true
  try {
    const { start, end } = getDefaultDateRange()
    const payload = {
      symbol: symbol.value,
      indicator: selectedIndicator.value,
      start,
      end
    }

    if (selectedIndicator.value === 'SMA' || selectedIndicator.value === 'EMA') {
      payload.window = 20
    }

    const res = await engineApi.computeIndicator(payload)
    indicatorResult.value = res
  } catch (error) {
    console.error('Load indicator error:', error)
    ElMessage.error(error.response?.data?.detail || '计算技术指标失败')
    indicatorResult.value = null
  } finally {
    loadingIndicator.value = false
  }
}

const indicatorSummary = computed(() => {
  if (!indicatorResult.value) return null

  const result = indicatorResult.value
  const dates = result.dates || []

  if (selectedIndicator.value === 'MACD') {
    const macdArr = result.macd || []
    const signalArr = result.signal || []
    if (!macdArr.length || !signalArr.length) return null
    const latestIndex = macdArr.length - 1
    return {
      latestValue: `MACD=${macdArr[latestIndex].toFixed(4)}, Signal=${signalArr[latestIndex].toFixed(4)}`,
      extra: `快线=${result.fast}, 慢线=${result.slow}, 信号线=${result.signal_period}`
    }
  }

  const values = result.values || []
  if (!values.length) return null
  const latest = values[values.length - 1]
  const latestDate = dates[dates.length - 1]
  return {
    latestValue: `${selectedIndicator.value}(${latestDate}) = ${Number(latest).toFixed(4)}`,
    extra: result.window ? `窗口期：${result.window}` : ''
  }
})

onMounted(() => {
  if (symbol.value) {
    loadPrices()
  }
})
</script>

<style scoped>
.stock-detail {
  padding: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.header {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.symbol-info {
  flex: 1;
}

.symbol-info h2 {
  margin: 0;
}

.hint {
  margin-top: 0.25rem;
  color: #888;
  font-size: 0.9rem;
}

.chart-card,
.indicator-card {
  width: 100%;
}

.indicator-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.empty {
  padding: 1rem;
  color: #888;
  text-align: center;
}
</style>
