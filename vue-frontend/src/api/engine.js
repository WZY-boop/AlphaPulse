import axios from 'axios'

// 独立的 Python 引擎客户端，不复用后端的 Axios 实例
// 方便在本地开发和 Docker 部署中直接通过 8000 端口访问 FastAPI
const engineClient = axios.create({
  baseURL: 'http://localhost:8000/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

const engineApi = {
  // 价格数据
  getPrices: (symbol, params) => engineClient.get(`/prices/${symbol}`, { params }),

  // 技术指标
  computeIndicator: (data) => engineClient.post('/indicators/compute', data),

  // 回测
  runBacktest: (data) => engineClient.post('/backtests/run', data)
}

export default engineApi
