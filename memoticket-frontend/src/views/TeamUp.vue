<template>
  <div class="page-container">
    <div class="header">
      <h2>👥 组队活动</h2>
      <el-button type="success" @click="showPublish = true">发起组队</el-button>
    </div>

    <!-- 组队列表 -->
    <div class="list-container">
      <div v-for="item in teamList" :key="item.id" class="list-card" @click="openDetail(item)">
        <h3>{{ item.title }}</h3>
        <p>📍 地点：{{ item.location }}</p>
        <p>👤 发起人：{{ item.initiator }}</p>
        <el-tag size="small" type="warning">点击查看详情</el-tag>
      </div>
    </div>

    <!-- 详情弹窗 -->
    <el-dialog v-model="showDetail" title="活动详情" width="400px">
      <h3>{{ currentDetail?.title }}</h3>
      <p>{{ currentDetail?.desc }}</p>
      <p>集合地点：{{ currentDetail?.location }}</p>
      <p>联系方式：{{ currentDetail?.contact }}</p>
    </el-dialog>

    <!-- 发布弹窗 -->
    <el-dialog v-model="showPublish" title="发起组队" width="400px">
      <el-input v-model="form.title" placeholder="活动主题（如：周末爬山）" class="mb-10" />
      <el-input v-model="form.location" placeholder="集合地点" class="mb-10" />
      <el-input v-model="form.desc" type="textarea" placeholder="活动详情" class="mb-10" />
      <template #footer>
        <el-button @click="showPublish = false">取消</el-button>
        <el-button type="primary" :loading="isSaving" @click="submitForm">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const showPublish = ref(false)
const showDetail = ref(false)
const isSaving = ref(false)
const currentDetail = ref(null)

const teamList = ref([
  { id: 1, title: '周末密室逃脱拼车', location: '市南区某商场', initiator: 'A同学', desc: '差两个人，恐怖本，胆子大的来！', contact: 'wx: 12345' },
  { id: 2, title: '独立游戏交流茶话会', location: '大学路咖啡厅', initiator: 'B同学', desc: '一起聊聊最近玩的独立游戏。', contact: 'qq群: 888888' }
])

const form = ref({ title: '', location: '', desc: '' })

const openDetail = (item) => {
  currentDetail.value = item
  showDetail.value = true
}

const submitForm = async () => {
  if (!form.value.title || !form.value.location) {
    return ElMessage.warning('主题和地点不能为空')
  }
  isSaving.value = true
  try {
    // 【预留接口】const res = await axios.post('/api/teams', form.value)
    await new Promise(resolve => setTimeout(resolve, 500))
    teamList.value.unshift({
      id: Date.now(),
      title: form.value.title,
      location: form.value.location,
      initiator: '我',
      desc: form.value.desc,
      contact: '暂无'
    })
    ElMessage.success('发布成功！')
    showPublish.value = false
    form.value = { title: '', location: '', desc: '' }
  } finally {
    isSaving.value = false
  }
}
</script>

<style scoped>
.page-container { padding: 20px; max-width: 800px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.list-container { display: flex; flex-direction: column; gap: 15px; }
.list-card { background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); cursor: pointer; transition: 0.2s; }
.list-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
.list-card h3 { margin: 0 0 10px 0; color: #333; }
.list-card p { margin: 5px 0; color: #666; font-size: 14px; }
.mb-10 { margin-bottom: 10px; display: block; }
</style>
