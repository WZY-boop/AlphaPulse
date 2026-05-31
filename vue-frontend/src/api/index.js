import axios from 'axios'
import router from '../router'

const api = axios.create({
  baseURL: 'http://localhost:8080', // Java 后端地址
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    // Handle 401 Unauthorized - Token expired or invalid
    if (error.response?.status === 401) {
      // Clear authentication data
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      
      // Redirect to login page if not already there
      if (router.currentRoute.value.path !== '/login') {
        router.push('/login')
      }
    }
    
    // Handle errors
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export default api
