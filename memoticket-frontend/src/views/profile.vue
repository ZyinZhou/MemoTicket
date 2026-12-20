<template>
  <div class="profile-container">
    <div class="sidebar">
      <el-avatar :size="80" src="https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png" />
      <h3>?? ID: {{ userId }}</h3>
      <p style="color: gray; font-size: 12px;">????????</p>

      <el-menu :default-active="$route.path" class="menu" router>
        <el-menu-item index="/profile">????</el-menu-item>
        <el-menu-item index="/tickets">????</el-menu-item>
        <el-menu-item index="/my/shares">????</el-menu-item>
        <el-menu-item index="/achievements">????</el-menu-item>
      </el-menu>

      <el-button type="danger" plain style="margin-top: 20px; width: 80%;" @click="handleLogout">????</el-button>
    </div>

    <div class="main-content">
      <el-card>
        <h2>????</h2>
        <p style="color: #999; margin-top: 10px;">???????????????????????????</p>
        <el-form label-width="100px" style="max-width: 500px; margin-top: 20px;">
          <el-form-item label="????">
            <el-input placeholder="????????????" disabled></el-input>
          </el-form-item>
          <el-form-item label="????">
            <el-input type="textarea" :rows="4" placeholder="????????????" disabled></el-input>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" disabled>????</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userId = ref(localStorage.getItem('user_id'))

const handleLogout = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('user_id')
  ElMessage.success('?????')
  router.push('/login')
}
</script>

<style scoped>
.profile-container {
  display: flex;
  min-height: 100vh;
  padding: 20px;
  box-sizing: border-box;
  background-color: #f5f7fa;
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
  margin-right: 20px;
}

.menu {
  width: 100%;
  margin-top: 20px;
  border-right: none;
}

.main-content {
  flex: 1;
}

@media (max-width: 768px) {
  .profile-container { flex-direction: column; }
  .sidebar { width: auto; margin-right: 0; margin-bottom: 16px; }
}
</style>
