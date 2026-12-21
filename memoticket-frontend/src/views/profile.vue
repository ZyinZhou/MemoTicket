<template>
  <div class="profile-container">
    <div class="sidebar">
      <el-avatar :size="80" src="https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png" />
      <h3>{{ profile.nickname || profile.username || ('用户 ID: ' + userId) }}</h3>
      <p class="side-sub">{{ profile.username ? ('账号：' + profile.username) : ('用户 ID: ' + userId) }}</p>

      <el-menu :default-active="$route.path" class="menu" router>
        <el-menu-item index="/profile">账号设置</el-menu-item>
        <el-menu-item index="/tickets">我的票夹</el-menu-item>
        <el-menu-item index="/my/shares">我的分享</el-menu-item>
        <el-menu-item index="/achievements">我的成就</el-menu-item>
      </el-menu>

      <el-button type="danger" plain class="logout-btn" @click="handleLogout">退出登录</el-button>
    </div>

    <div class="main-content">
      <el-card v-loading="loading">
        <div class="card-head">
          <div>
            <h2>账号设置</h2>
            <p class="hint">完善昵称、简介和兴趣信息，方便在社区中展示和匹配内容。</p>
          </div>
          <el-button @click="loadProfile" :loading="loading">刷新</el-button>
        </div>

        <el-alert
          v-if="errorMessage"
          :title="errorMessage"
          type="warning"
          show-icon
          :closable="false"
          class="mb16"
        />

        <el-form label-width="100px" class="profile-form" :model="form">
          <el-form-item label="用户名">
            <el-input :model-value="profile.username" disabled />
          </el-form-item>
          <el-form-item label="用户昵称">
            <el-input v-model="form.nickname" maxlength="50" show-word-limit placeholder="请输入昵称" />
          </el-form-item>
          <el-form-item label="个人简介">
            <el-input
              v-model="form.bio"
              type="textarea"
              :rows="4"
              maxlength="500"
              show-word-limit
              placeholder="介绍一下自己吧"
            />
          </el-form-item>
          <el-form-item label="兴趣标签">
            <el-select
              v-model="form.interests"
              multiple
              filterable
              collapse-tags
              collapse-tags-tooltip
              placeholder="选择你感兴趣的内容"
              class="full-width"
            >
              <el-option
                v-for="item in interestOptions"
                :key="item.id"
                :label="item.name"
                :value="item.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleSave">保存修改</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getUserInfoApi, updateUserInfoApi } from '../api/user'
import { getInterestListApi } from '../api/interest'

const router = useRouter()
const userId = ref(localStorage.getItem('user_id') || '')
const loading = ref(false)
const saving = ref(false)
const errorMessage = ref('')
const interestOptions = ref([])

const profile = reactive({
  username: '',
  nickname: '',
  bio: '',
  interests: []
})

const form = reactive({
  nickname: '',
  bio: '',
  interests: []
})

const normalizeProfile = (data) => {
  const d = data || {}
  const interests = Array.isArray(d.interests) ? d.interests : []
  return {
    username: d.username || '',
    nickname: d.nickname || '',
    bio: d.bio || '',
    interests: interests.map((it) => ({
      id: Number(it.id ?? it.interestId),
      name: it.name || it.interestName || ''
    })).filter((it) => Number.isFinite(it.id))
  }
}

const applyProfile = (p) => {
  profile.username = p.username
  profile.nickname = p.nickname
  profile.bio = p.bio
  profile.interests = p.interests
  form.nickname = p.nickname
  form.bio = p.bio
  form.interests = p.interests.map((it) => it.id)
}

const loadInterests = async () => {
  try {
    const res = await getInterestListApi()
    const arr = Array.isArray(res?.data) ? res.data : []
    interestOptions.value = arr
      .map((it) => ({ id: Number(it.id ?? it.interestId), name: it.name || it.interestName || '' }))
      .filter((it) => Number.isFinite(it.id) && it.name)
  } catch {
    interestOptions.value = []
  }
}

const loadProfile = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await getUserInfoApi()
    applyProfile(normalizeProfile(res?.data))
  } catch (error) {
    errorMessage.value = error?.response?.data?.msg || error?.message || '加载个人信息失败，请稍后重试'
  } finally {
    loading.value = false
  }
}

const handleSave = async () => {
  saving.value = true
  try {
    const payload = {
      nickname: form.nickname.trim(),
      bio: form.bio.trim(),
      interests: form.interests.map((id) => Number(id)).filter((id) => Number.isFinite(id) && id > 0)
    }
    const res = await updateUserInfoApi(payload)
    ElMessage.success(res?.msg || '保存成功')
    await loadProfile()
  } catch (error) {
    // request 拦截器已提示，这里兜底
    if (!error?.response?.data?.msg && !error?.message) {
      ElMessage.error('保存失败，请稍后重试')
    }
  } finally {
    saving.value = false
  }
}

const handleLogout = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('user_id')
  ElMessage.success('已退出登录')
  router.push('/login')
}

onMounted(async () => {
  await Promise.all([loadInterests(), loadProfile()])
})
</script>

<style scoped>
.profile-container {
  display: flex;
  min-height: 100vh;
  padding: 20px;
  box-sizing: border-box;
  background-color: #f5f7fa;
  gap: 20px;
}

.sidebar {
  width: 250px;
  display: flex;
  flex-direction: column;
  align-items: center;
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.side-sub {
  color: #888;
  font-size: 12px;
  margin: 4px 0 0;
  word-break: break-all;
  text-align: center;
}

.menu {
  width: 100%;
  margin-top: 20px;
  border-right: none;
}

.logout-btn {
  margin-top: 20px;
  width: 80%;
}

.main-content {
  flex: 1;
  min-width: 0;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 8px;
}

.card-head h2 {
  margin: 0;
}

.hint {
  color: #888;
  margin: 8px 0 0;
  font-size: 13px;
}

.profile-form {
  max-width: 640px;
  margin-top: 16px;
}

.full-width {
  width: 100%;
}

.mb16 {
  margin-bottom: 16px;
}

@media (max-width: 900px) {
  .profile-container {
    flex-direction: column;
  }
  .sidebar {
    width: auto;
  }
}
</style>