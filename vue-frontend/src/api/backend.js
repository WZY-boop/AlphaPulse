import api from './index'

const backendApi = {
  // 用户相关 API
  register: (data) => api.post('/api/users/register', data),
  login: (data) => api.post('/api/users/login', data),
  getCurrentUser: () => api.get('/api/users/me'),
  
  // 账户相关 API
  getAccount: (id) => api.get(`/api/accounts/${id}`),
  deposit: (id, amount) => api.post(`/api/accounts/${id}/deposit`, { amount }),
  
  // 策略相关 API
  getStrategies: () => api.get('/api/strategies'),
  createStrategy: (data) => api.post('/api/strategies', data),
  updateStrategy: (id, data) => api.put(`/api/strategies/${id}`, data),
  deleteStrategy: (id) => api.delete(`/api/strategies/${id}`)
}

export default backendApi
