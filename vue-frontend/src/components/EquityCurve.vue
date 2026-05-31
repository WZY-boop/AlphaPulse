<template>
  <div class="equity-curve">
    <div ref="chartContainer" style="width: 100%; height: 400px;"></div>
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
      text: '资金曲线'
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
        type: 'line',
        data: props.data.map(item => item.equity),
        smooth: true
      }
    ]
  }
  
  chartInstance.setOption(option)
}
</script>

<style scoped>
.equity-curve {
  width: 100%;
}
</style>
