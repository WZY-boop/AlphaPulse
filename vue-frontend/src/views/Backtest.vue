<template>
  <div class="backtest">
    <el-card class="backtest-card">
      <template #header>
        <span>双均线策略回测</span>
      </template>

      <el-form :model="form" label-width="120px" class="backtest-form">
        <el-form-item label="股票代码">
          <stock-selector v-model="form.symbol" />
        </el-form-item>

        <el-form-item label="策略类型">
          <el-select v-model="form.strategy" disabled>
            <el-option label="双均线交叉 (sma_cross)" value="sma_cross" />
          </el-select>
        </el-form-item>

        <el-form-item label="快线窗口">
          <el-input-number v-model="form.fast" :min="2" :max="60" />
        </el-form-item>

        <el-form-item label="慢线窗口">
          <el-input-number v-model="form.slow" :min="form.fast + 1" :max="120" />
        </el-form-item>

        <el-form-item label="初始资金">
          <el-input-number
            v-model="form.initial_capital"
            :min="10000"
            :step="10000"
            :precision="0"
          />
        </el-form-item>

        <el-form-item label="起止日期">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="loading" @click="runBacktest">
            运行回测
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="result" class="result-card">
      <template #header>
        <span>回测结果</span>
      </template>

      <equity-curve :data="equityCurveData" />

      <div class="metrics">
        <el-descriptions title="核心指标" :column="2" border>
          <el-descriptions-item label="总收益率">
            {{ formatPercent(result.metrics.total_return) }}
          </el-descriptions-item>
          <el-descriptions-item label="最大回撤">
            {{ formatPercent(result.metrics.max_drawdown) }}
          </el-descriptions-item>
          <el-descriptions-item label="夏普比率">
            {{ formatNumber(result.metrics.sharpe_ratio) }}
          </el-descriptions-item>
          <el-descriptions-item label="胜率">
            {{ formatPercent(result.metrics.win_rate) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <div class="trades">
        <h3>交易明细</h3>
        <el-table :data="result.trades" height="260">
          <el-table-column prop="date" label="日期" width="110" />
          <el-table-column prop="action" label="操作" width="80" />
          <el-table-column prop="price" label="价格" width="100" />
          <el-table-column prop="quantity" label="数量" width="100" />
          <el-table-column prop="pnl" label="盈亏" />
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import StockSelector from '../components/StockSelector.vue'
import EquityCurve from '../components/EquityCurve.vue'
import engineApi from '../api/engine'
import { useAppStore } from '../store'

const appStore = useAppStore()

const form = ref({
  symbol: '',
  strategy: 'sma_cross',
  fast: 5,
  slow: 20,
  initial_capital: 100000
})

const dateRange = ref([])
const loading = ref(false)
const result = ref(null)
const equityCurveData = ref([])

const initDateRange = () => {
  const end = new Date()
  const start = new Date()
  start.setFullYear(end.getFullYear() - 1)

  const toDateString = (d) => d.toISOString().slice(0, 10)
  dateRange.value = [toDateString(start), toDateString(end)]
}

const runBacktest = async () => {
  if (!form.value.symbol) {
    ElMessage.warning('请先选择股票代码')
    return
  }
  if (!dateRange.value || dateRange.value.length !== 2) {
    ElMessage.warning('请选择起止日期')
    return
  }

  loading.value = true
  try {
    const [start, end] = dateRange.value
    const payload = {
      symbol: form.value.symbol,
      strategy: form.value.strategy,
      fast: form.value.fast,
      slow: form.value.slow,
      initial_capital: form.value.initial_capital,
      start,
      end
    }

    const res = await engineApi.runBacktest(payload)
    result.value = res
    appStore.setBacktestResult(res)

    const dates = res.equity_curve?.dates || []
    const values = res.equity_curve?.values || []
    equityCurveData.value = dates.map((d, i) => ({
      date: d,
      equity: values[i]
    }))
  } catch (error) {
    console.error('Run backtest error:', error)
    ElMessage.error(error.response?.data?.detail || '回测执行失败')
    result.value = null
    equityCurveData.value = []
  } finally {
    loading.value = false
  }
}

const formatPercent = (val) => {
  if (val == null) return '-'
  return `${(val * 100).toFixed(2)}%`
}

const formatNumber = (val) => {
  if (val == null) return '-'
  return Number(val).toFixed(2)
}

initDateRange()
</script>

<style scoped>
.backtest {
  padding: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.backtest-card,
.result-card {
  width: 100%;
}

.backtest-form {
  max-width: 720px;
}

.metrics {
  margin-top: 1.5rem;
}

.trades {
  margin-top: 1.5rem;
}
</style>
