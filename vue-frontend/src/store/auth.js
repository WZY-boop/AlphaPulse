import { defineStore } from 'pinia'
import backendApi from '../api/backend'
import router from '../router'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || null,
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    isAuthenticated: !!localStorage.getItem('token')
  }),

  getters: {
    isLoggedIn: (state) => {
      // 检查token和user是否存在，并且token未过期
      if (!state.token || !state.user) {
        return false
      }
      // 检查token是否过期
      try {
        const parts = state.token.split('.')
        if (parts.length !== 3) {
          return false
        }
        const payload = JSON.parse(atob(parts[1]))
        if (payload.exp) {
          const now = Math.floor(Date.now() / 1000)
          if (payload.exp < now) {
            return false
          }
        }
        return true
      } catch (error) {
        console.error('Token解析失败:', error)
        return false
      }
    }
  },

  actions: {
    async login(username, password) {
      try {
        const response = await backendApi.login({ username, password })
        if (response.code === 200 && response.data) {
          this.token = response.data.token
          this.user = response.data.user
          this.isAuthenticated = true
          
          // 保存到 localStorage
          localStorage.setItem('token', this.token)
          localStorage.setItem('user', JSON.stringify(this.user))
          
          return { success: true }
        } else {
          return { success: false, message: response.message || 'Login failed' }
        }
      } catch (error) {
        console.error('Login error:', error)
        return { 
          success: false, 
          message: error.response?.data?.message || error.message || 'Login failed' 
        }
      }
    },

    async register(username, email, password) {
      try {
        const response = await backendApi.register({ username, email, password })
        if (response.code === 200) {
          // 注册成功后自动登录
          return await this.login(username, password)
        } else {
          return { success: false, message: response.message || 'Registration failed' }
        }
      } catch (error) {
        console.error('Registration error:', error)
        return { 
          success: false, 
          message: error.response?.data?.message || error.message || 'Registration failed' 
        }
      }
    },

    async fetchCurrentUser() {
      try {
        const response = await backendApi.getCurrentUser()
        if (response.code === 200 && response.data) {
          this.user = response.data
          localStorage.setItem('user', JSON.stringify(this.user))
          return { success: true }
        }
        return { success: false }
      } catch (error) {
        console.error('Fetch current user error:', error)
        // 如果获取用户信息失败，可能是 token 过期，清除认证状态
        if (error.response?.status === 401) {
          this.logout()
        }
        return { success: false }
      }
    },

    logout() {
      this.token = null
      this.user = null
      this.isAuthenticated = false
      
      // 清除 localStorage
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      
      // 跳转到登录页
      router.push('/login')
    },

    // 检查 token 是否过期（解析 JWT payload）
    checkTokenExpiry() {
      if (!this.token) {
        return false
      }
      
      try {
        // JWT格式：header.payload.signature
        const parts = this.token.split('.')
        if (parts.length !== 3) {
          // 无效的token格式
          this.logout()
          return false
        }
        
        // 解析payload（Base64解码）
        const payload = JSON.parse(atob(parts[1]))
        
        // 检查过期时间（exp字段是Unix时间戳，单位：秒）
        if (payload.exp) {
          const now = Math.floor(Date.now() / 1000) // 当前时间（秒）
          if (payload.exp < now) {
            // Token已过期
            this.logout()
            return false
          }
        }
        
        return true
      } catch (error) {
        console.error('Token解析失败:', error)
        // 解析失败，清除token
        this.logout()
        return false
      }
    }
  }
})
