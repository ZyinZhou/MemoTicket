<template>
  <CommunityPage active="">
    <div class="page-wrap">
      <div class="page-head">
        <div>
          <h2>设置</h2>
          <p>管理当前账号的本地登录状态。</p>
        </div>
      </div>
      <el-card>
        <div class="row">
          <div>
            <div class="label">当前账号</div>
            <div class="value">{{ displayName }}</div>
          </div>
        </div>
        <el-divider />
        <div class="row">
          <div>
            <div class="label">退出登录</div>
            <div class="desc">退出后需要重新登录才能使用个人主页、票夹等功能。</div>
          </div>
          <el-button type="danger" plain @click="logout">退出登录</el-button>
        </div>
      </el-card>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { clearCachedProfile, displayName as getDisplayName, MESSAGES_UPDATED_EVENT } from '../utils/user'
import { logoutApi } from '../api/user'

const router = useRouter()
const displayName = computed(() => getDisplayName())

const logout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning', confirmButtonText: '退出', cancelButtonText: '取消' })
    try { await logoutApi() } catch {}
    localStorage.removeItem('token')
    localStorage.removeItem('user_id')
    clearCachedProfile()
    window.dispatchEvent(new Event(MESSAGES_UPDATED_EVENT))
    ElMessage.success('已退出登录')
    router.push('/login')
  } catch {}
}
</script>

<style scoped>
.page-wrap { max-width: 900px; margin: 0 auto; }
.page-head { margin-bottom: 16px; }
.page-head h2 { margin: 0; color: #303133; }
.page-head p { margin: 6px 0 0; color: #909399; font-size: 13px; }
.row { display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.label { font-size: 15px; color: #303133; font-weight: 500; }
.value { margin-top: 6px; color: #606266; }
.desc { margin-top: 6px; color: #909399; font-size: 13px; }
</style>
