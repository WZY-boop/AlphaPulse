<template>
  <div class="kline-chart">
    <div ref="chartContainer" style="width: 100%; height: 500px;"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  data: {
    type: Array,
    default: () => []
  }
})

const chartContainer = ref(null)
let chartInstance = null

onMounted(() => {
  if (chartContainer.value) {
    chartInstance = echarts.init(chartContainer.value)
    updateChart()
  }
})

watch(() => props.data, () => {
  updateChart()
}, { deep: true })

const updateChart = () => {
  if (!chartInstance || !props.data.length) return
  
  const option = {
    title: {
      text: 'K线图'
    },
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: props.data.map(item => item.date)
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        type: 'candlestick',
        data: props.data.map(item => [item.open, item.close, item.low, item.high])
      }
    ]
  }
  
  chartInstance.setOption(option)
}
</script>

<style scoped>
.kline-chart {
  width: 100%;
}
</style>
