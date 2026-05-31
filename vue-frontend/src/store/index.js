import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    user: null,
    currentStock: null,
    backtestResult: null
  }),
  actions: {
    setUser(user) {
      this.user = user
    },
    setCurrentStock(symbol) {
      this.currentStock = symbol
    },
    setBacktestResult(result) {
      this.backtestResult = result
    }
  }
})
