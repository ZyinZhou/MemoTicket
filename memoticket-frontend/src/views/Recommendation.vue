<template>
  <div class="page-container">
    <div class="header">
      <h2>📢 推荐与避雷</h2>
      <el-button type="primary" @click="showPublish = true">发布内容</el-button>
    </div>

    <!-- 类别切换 -->
    <div class="tabs">
      <button :class="{ active: currentTab === 'recommend' }" @click="currentTab = 'recommend'">👍 推荐</button>
      <button :class="{ active: currentTab === 'avoid' }" @click="currentTab = 'avoid'">👎 避雷</button>
    </div>

    <!-- 列表展示 -->
    <div class="list-container">
      <div v-for="item in filteredList" :key="item.id" class="list-card">
        <h3>{{ item.title }}</h3>
        <p>{{ item.content }}</p>
        <small>发布人: {{ item.author }}</small>
      </div>
      <div v-if="filteredList.length === 0" class="empty">暂无内容哦~</div>
    </div>

    <!-- 发布弹窗 -->
    <el-dialog v-model="showPublish" title="发布内容" width="400px">
      <el-input v-model="form.title" placeholder="请输入标题" class="mb-10" />
      <el-input v-model="form.content" type="textarea" placeholder="详细描述" class="mb-10" />
      <el-select v-model="form.type" placeholder="选择类别" class="mb-10">
        <el-option label="推荐" value="recommend" />
        <el-option label="避雷" value="avoid" />
      </el-select>
      <template #footer>
        <el-button @click="showPublish = false">取消</el-button>
        <el-button type="primary" :loading="isSaving" @click="submitForm">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'

const currentTab = ref('recommend')
const showPublish = ref(false)
const isSaving = ref(false)

// 模拟后端数据
const listData = ref([
  { id: 1, type: 'recommend', title: '绝对要看的神作！', content: '这部动漫的作画和剧情直接拉满，强烈推荐。', author: '小明' },
  { id: 2, type: 'avoid', title: '千万别去这家店', content: '又贵又难吃，纯纯的踩雷。', author: '小红' },
  { id: 3, type: 'recommend', title: '徒步好去处', content: '周末去的这座山风景很好，难度也不高。', author: '小刚' }
])

const form = ref({ title: '', content: '', type: 'recommend' })

// 根据选中的 Tab 过滤列表
const filteredList = computed(() => listData.value.filter(item => item.type === currentTab.value))

const submitForm = async () => {
  if (!form.value.title || !form.value.content) {
    return ElMessage.warning('标题和内容不能为空！')
  }
  isSaving.value = true
  try {
    // 【预留接口】const res = await axios.post('/api/recommendations', form.value)
    await new Promise(resolve => setTimeout(resolve, 500)) // 模拟请求延迟
    
    // 前端假数据追加，让页面能立刻看到效果
    listData.value.unshift({
      id: Date.now(),
      type: form.value.type,
      title: form.value.title,
      content: form.value.content,
      author: '我'
    })
    ElMessage.success('发布成功！')
    showPublish.value = false
    form.value = { title: '', content: '', type: 'recommend' }
  } catch (error) {
    ElMessage.error('发布失败')
  } finally {
    isSaving.value = false
  }
}
</script>

<style scoped>
.page-container { padding: 20px; max-width: 800px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.tabs { display: flex; gap: 10px; margin-bottom: 20px; }
.tabs button { padding: 8px 16px; border: 1px solid #ddd; background: white; border-radius: 20px; cursor: pointer; }
.tabs button.active { background: #409EFF; color: white; border-color: #409EFF; }
.list-container { display: flex; flex-direction: column; gap: 15px; }
.list-card { background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
.list-card h3 { margin: 0 0 10px 0; color: #333; }
.list-card p { margin: 0 0 10px 0; color: #666; }
.list-card small { color: #999; }
.empty { text-align: center; color: #999; padding: 20px; }
.mb-10 { margin-bottom: 10px; display: block; }
</style>
