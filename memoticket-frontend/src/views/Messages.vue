<template>
  <CommunityPage active="">
    <div class="page-wrap">
      <div class="page-head">
        <div>
          <h2>私信</h2>
          <p>查看其他用户发来的私信。未读消息会以醒目标记显示。</p>
        </div>
      </div>
      <el-card>
        <div class="empty-wrap">
          <el-badge is-dot :hidden="unreadCount === 0" class="dot">
            <el-icon :size="42" color="#a0cfff"><ChatDotRound /></el-icon>
          </el-badge>
          <h3>暂无私信</h3>
          <p v-if="unreadCount > 0">你有 {{ unreadCount }} 条未读消息（本地标记），当前版本尚未接入私信后端接口。</p>
          <p v-else>当前版本暂未接入私信后端接口，后续可在这里查看和回复消息。</p>
        </div>
      </el-card>
    </div>
  </CommunityPage>
</template>

<script setup>
import { ref } from 'vue'
import { ChatDotRound } from '@element-plus/icons-vue'
import CommunityPage from '../components/CommunityPage.vue'

const unreadCount = ref(Number(localStorage.getItem('memoticket_unread_messages') || 0))
</script>

<style scoped>
.page-wrap { max-width: 900px; margin: 0 auto; }
.page-head { margin-bottom: 16px; }
.page-head h2 { margin: 0; color: #303133; }
.page-head p { margin: 6px 0 0; color: #909399; font-size: 13px; }
.empty-wrap { padding: 50px 20px; text-align: center; color: #606266; }
.empty-wrap h3 { margin: 16px 0 8px; color: #303133; }
.empty-wrap p { margin: 0; color: #909399; line-height: 1.7; }
.dot { display: inline-flex; }
</style>
