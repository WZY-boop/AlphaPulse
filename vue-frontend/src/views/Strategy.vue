<template>
  <div class="strategy">
    <el-card class="strategy-card">
      <template #header>
        <span>策略管理</span>
      </template>

      <el-form :model="form" label-width="120px" class="strategy-form">
        <el-form-item label="策略名称">
          <el-input v-model="form.name" placeholder="请输入策略名称" />
        </el-form-item>

        <el-form-item label="参数(JSON)">
          <el-input
            v-model="form.parametersJson"
            type="textarea"
            :rows="4"
            placeholder='例如：{"fast":5,"slow":20}'
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="saving" @click="saveStrategy">
            新增策略
          </el-button>
        </el-form-item>
      </el-form>

      <div class="list">
        <h3>我的策略</h3>
        <el-table :data="strategies" v-loading="loading">
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="name" label="名称" />
          <el-table-column prop="createdAt" label="创建时间" />
          <el-table-column label="操作" width="120">
            <template #default="scope">
              <el-button type="danger" size="small" @click="removeStrategy(scope.row)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import backendApi from '../api/backend'
import { useAuthStore } from '../store/auth'

const authStore = useAuthStore()

const strategies = ref([])
const loading = ref(false)
const saving = ref(false)

const form = ref({
  name: '',
  parametersJson: '{"fast":5,"slow":20}'
})

const loadStrategies = async () => {
  if (!authStore.user?.id) return

  loading.value = true
  try {
    const res = await backendApi.getStrategies()
    if (res && res.data) {
      strategies.value = res.data
    } else {
      strategies.value = []
    }
  } catch (error) {
    console.error('Load strategies error:', error)
    ElMessage.error(error.response?.data?.message || '加载策略列表失败')
    strategies.value = []
  } finally {
    loading.value = false
  }
}

const saveStrategy = async () => {
  if (!authStore.user?.id) {
    ElMessage.warning('请先登录')
    return
  }
  if (!form.value.name) {
    ElMessage.warning('请输入策略名称')
    return
  }

  let params
  try {
    params = form.value.parametersJson ? JSON.parse(form.value.parametersJson) : {}
  } catch (e) {
    ElMessage.error('参数 JSON 格式错误')
    return
  }

  saving.value = true
  try {
    const payload = {
      name: form.value.name,
      parameters: params
    }
    await backendApi.createStrategy(payload)
    ElMessage.success('策略创建成功')
    form.value.name = ''
    await loadStrategies()
  } catch (error) {
    console.error('Create strategy error:', error)
    ElMessage.error(error.response?.data?.message || '创建策略失败')
  } finally {
    saving.value = false
  }
}

const removeStrategy = async (row) => {
  try {
    await backendApi.deleteStrategy(row.id)
    ElMessage.success('删除成功')
    await loadStrategies()
  } catch (error) {
    console.error('Delete strategy error:', error)
    ElMessage.error(error.response?.data?.message || '删除策略失败')
  }
}

onMounted(() => {
  loadStrategies()
})
</script>

<style scoped>
.strategy {
  padding: 2rem;
  display: flex;
  justify-content: center;
}

.strategy-card {
  width: 100%;
  max-width: 960px;
}

.strategy-form {
  max-width: 720px;
}

.list {
  margin-top: 2rem;
}
</style>
