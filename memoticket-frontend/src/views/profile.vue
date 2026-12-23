<template>
  <CommunityPage active="">
    <div class="profile-page">
      <el-card v-loading="loading">
        <div class="card-head">
          <div>
            <h2>个人资料</h2>
            <p class="hint">这里是你的账号资料设置，可修改昵称、简介和兴趣标签。</p>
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

        <el-form ref="formRef" :model="profile" :rules="rules" label-width="88px" class="profile-form">
          <el-form-item label="头像">
            <div class="avatar-row">
              <el-avatar :size="72" :src="profile.avatar || undefined" class="profile-avatar">{{ avatarText }}</el-avatar>
              <div class="avatar-actions">
                <input ref="avatarInput" type="file" accept="image/*" class="hidden-file" @change="onAvatarChange" />
                <el-button @click="triggerAvatar">上传图片</el-button>
                <el-button v-if="profile.avatar" text @click="clearAvatar">移除头像</el-button>
                <div class="muted">支持 jpg/png/webp，小图效果更好。</div>
              </div>
            </div>
          </el-form-item>

          <el-form-item label="用户名">
            <el-input v-model="profile.username" disabled />
          </el-form-item>

          <el-form-item label="昵称" prop="nickname">
            <el-input v-model="profile.nickname" maxlength="100" show-word-limit placeholder="输入昵称" />
          </el-form-item>

          <el-form-item label="个人简介" prop="bio">
            <el-input
              v-model="profile.bio"
              type="textarea"
              :rows="4"
              maxlength="500"
              show-word-limit
              placeholder="介绍一下自己"
            />
          </el-form-item>

          <el-form-item label="兴趣标签">
            <div class="interest-wrap">
              <el-select
                v-model="selectedInterestIds"
                multiple
                filterable
                collapse-tags
                collapse-tags-tooltip
                placeholder="选择兴趣标签"
                class="interest-select"
              >
                <el-option
                  v-for="item in interestOptions"
                  :key="item.id"
                  :label="item.name"
                  :value="item.id"
                />
              </el-select>
              <div class="selected-tags">
                <el-tag v-for="tag in selectedInterests" :key="tag.id" class="tag" effect="plain">{{ tag.name }}</el-tag>
                <span v-if="selectedInterests.length === 0" class="muted">暂未选择兴趣标签</span>
              </div>
            </div>
          </el-form-item>

          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleSave">保存资料</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </CommunityPage>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CommunityPage from '../components/CommunityPage.vue'
import { getUserInfoApi, updateUserInfoApi } from '../api/user'
import { getInterestListApi } from '../api/interest'
import { setCachedProfile } from '../utils/user'

const formRef = ref()
const avatarInput = ref(null)
const loading = ref(false)
const saving = ref(false)
const errorMessage = ref('')
const interestOptions = ref([])
const selectedInterestIds = ref([])

const profile = reactive({
  username: '',
  nickname: '',
  bio: '',
  avatar: '',
  interests: []
})

const rules = {
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 100, message: '昵称长度需在 1-100 个字符内', trigger: 'blur' }
  ],
  bio: [{ max: 500, message: '个人简介不能超过 500 个字符', trigger: 'blur' }]
}

const selectedInterests = computed(() => {
  const map = new Map(interestOptions.value.map((item) => [item.id, item]))
  return selectedInterestIds.value.map((id) => map.get(id)).filter(Boolean)
})

const avatarText = computed(() => (profile.nickname || profile.username || '我').slice(0, 1))

const normalizeInterest = (item) => {
  const id = Number(item?.id ?? item?.interestId ?? item?.InterestId)
  const name = String(item?.name ?? item?.Name ?? item?.interestName ?? '').trim()
  if (!Number.isInteger(id) || id <= 0 || !name) return null
  return { id, name }
}

const applyProfile = (data) => {
  profile.username = data?.username || ''
  profile.nickname = data?.nickname || ''
  profile.bio = data?.bio || ''
  profile.avatar = data?.avatar || data?.avatar_url || ''
  const interests = Array.isArray(data?.interests) ? data.interests.map(normalizeInterest).filter(Boolean) : []
  profile.interests = interests
  selectedInterestIds.value = interests.map((item) => item.id)
  setCachedProfile({ username: profile.username, nickname: profile.nickname, bio: profile.bio, avatar: profile.avatar, interests })
}

const loadInterests = async () => {
  try {
    const res = await getInterestListApi()
    const rows = Array.isArray(res?.data) ? res.data : []
    interestOptions.value = rows.map(normalizeInterest).filter(Boolean)
  } catch (e) {
    interestOptions.value = []
  }
}

const loadProfile = async () => {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await getUserInfoApi()
    applyProfile(res?.data || {})
  } catch (e) {
    errorMessage.value = e?.response?.data?.msg || e?.message || '加载个人资料失败，请稍后重试'
  } finally {
    loading.value = false
  }
}

const triggerAvatar = () => avatarInput.value?.click()
const clearAvatar = () => { profile.avatar = '' }
const onAvatarChange = (e) => {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) { ElMessage.warning('请选择图片文件'); return }
  if (file.size > 2 * 1024 * 1024) { ElMessage.warning('图片过大，请选择 2MB 以内的图片'); return }
  const reader = new FileReader()
  reader.onload = () => { profile.avatar = String(reader.result || '') }
  reader.readAsDataURL(file)
}

const handleSave = async () => {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  errorMessage.value = ''
  try {
    const res = await updateUserInfoApi({
      nickname: profile.nickname.trim(),
      bio: profile.bio,
      avatar: profile.avatar,
      interests: [...selectedInterestIds.value],
      interestIds: [...selectedInterestIds.value]
    })
    applyProfile(res?.data || { ...profile, interests: selectedInterests.value })
    ElMessage.success(res?.msg || '保存成功')
  } catch (e) {
    const msg = e?.response?.data?.msg || e?.message || '保存失败，请稍后重试'
    errorMessage.value = msg
    ElMessage.error(msg)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await loadInterests()
  await loadProfile()
})
</script>

<style scoped>
.profile-page { max-width: 900px; margin: 0 auto; }
.card-head { display: flex; justify-content: space-between; gap: 16px; align-items: flex-start; margin-bottom: 8px; }
.card-head h2 { margin: 0; color: #303133; }
.hint { margin: 6px 0 0; color: #909399; font-size: 13px; }
.mb16 { margin-bottom: 16px; }
.profile-form { max-width: 720px; margin-top: 10px; }
.interest-wrap { width: 100%; }
.interest-select { width: 100%; }
.selected-tags { margin-top: 10px; min-height: 24px; }
.tag { margin: 0 8px 8px 0; }
.muted { color: #909399; font-size: 13px; }
.avatar-row { display: flex; align-items: center; gap: 16px; }
.profile-avatar { background: linear-gradient(135deg, #409eff, #7c4dff); color: #fff; font-size: 24px; font-weight: 700; flex-shrink: 0; }
.avatar-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.hidden-file { display: none; }
</style>
