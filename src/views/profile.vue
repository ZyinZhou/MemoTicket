<template>
    <CommunityPage>
        <div class="profile-page">
            <div class="page-head">
                <router-link to="/" class="back-link">← 返回首页</router-link>
                <h1>个人中心</h1>
                <p>管理你的账号、票夹、分享与成就。</p>
            </div>

            <div class="profile-layout">
                <aside class="sidebar">
                    <el-avatar :size="80" class="profile-avatar">{{ avatarText }}</el-avatar>
                    <h3 class="profile-name">{{ nickname }}</h3>
                    <p class="profile-id">用户 ID: {{ userId || '未登录' }}</p>

                    <el-menu :default-active="$route.path" class="menu" router>
                        <el-menu-item index="/profile">账号设置</el-menu-item>
                        <el-menu-item index="/tickets">我的票夹</el-menu-item>
                        <el-menu-item index="/my/shares">我的分享</el-menu-item>
                        <el-menu-item index="/achievements">我的成就</el-menu-item>
                    </el-menu>

                    <el-button type="danger" plain class="logout-btn" @click="handleLogout">
                        退出登录
                    </el-button>
                </aside>

                <div class="main-content">
                    <el-card class="profile-card">
                        <template #header>
                            <div class="card-header">
                                <span>账号信息</span>
                                <el-tag type="info" size="small">当前登录信息</el-tag>
                            </div>
                        </template>

                        <el-alert
                            type="info"
                            :closable="false"
                            show-icon
                            title="个人资料编辑接口暂未开放，以下信息来自当前登录状态"
                        />

                        <el-form label-width="90px" class="profile-form">
                            <el-form-item label="用户名">
                                <el-input :model-value="nickname" disabled />
                            </el-form-item>
                            <el-form-item label="用户 ID">
                                <el-input :model-value="userId ? String(userId) : '未登录'" disabled />
                            </el-form-item>
                            <el-form-item label="个人简介">
                                <el-input
                                    type="textarea"
                                    :rows="3"
                                    placeholder="个人简介功能暂未开放"
                                    disabled
                                />
                            </el-form-item>
                            <el-form-item>
                                <el-button type="primary" disabled>保存修改</el-button>
                            </el-form-item>
                        </el-form>
                    </el-card>

                    <div class="quick-grid">
                        <router-link to="/tickets" class="quick-card">
                            <span class="quick-icon">🎫</span>
                            <div>
                                <strong>我的票夹</strong>
                                <p>管理已记录的票根，并可直接发起分享</p>
                            </div>
                        </router-link>
                        <router-link to="/my/shares" class="quick-card">
                            <span class="quick-icon">📝</span>
                            <div>
                                <strong>我的分享</strong>
                                <p>查看、编辑或删除自己发布的分享</p>
                            </div>
                        </router-link>
                        <router-link to="/achievements" class="quick-card">
                            <span class="quick-icon">🏅</span>
                            <div>
                                <strong>我的成就</strong>
                                <p>查看已解锁徽章与成就进度</p>
                            </div>
                        </router-link>
                    </div>
                </div>
            </div>
        </div>
    </CommunityPage>
</template>

<script setup>
    import { computed, ref } from 'vue'
    import { useRouter } from 'vue-router'
    import { ElMessage, ElMessageBox } from 'element-plus'
    import CommunityPage from '../components/CommunityPage.vue'

    const router = useRouter()
    const userId = ref(localStorage.getItem('user_id'))
    const nickname = computed(() => localStorage.getItem('nickname') || '未命名用户')
    const avatarText = computed(() => nickname.value.slice(0, 1).toUpperCase())

    const handleLogout = async () => {
        try {
            await ElMessageBox.confirm('退出后需要重新登录才能访问票夹和分享管理。', '退出登录', {
                type: 'warning',
                confirmButtonText: '退出登录',
                cancelButtonText: '取消'
            })
        } catch {
            return
        }
        localStorage.removeItem('token')
        localStorage.removeItem('user_id')
        localStorage.removeItem('nickname')
        ElMessage.success('已退出登录')
        router.push('/login')
    }
</script>

<style scoped>
    .profile-page {
        padding-bottom: 12px;
    }

    .page-head h1 {
        margin: 6px 0 4px;
        font-size: 30px;
        font-weight: 700;
        color: #1f2d3d;
    }

    .page-head p {
        margin: 0 0 18px;
        font-size: 14px;
        color: #909399;
    }

    .back-link {
        font-size: 13px;
        color: #909399;
        text-decoration: none;
    }

    .back-link:hover {
        color: #409eff;
    }

    .profile-layout {
        display: flex;
        align-items: flex-start;
        gap: 20px;
    }

    .sidebar {
        width: 240px;
        flex-shrink: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: 22px 16px;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 14px;
    }

    .profile-avatar {
        background: linear-gradient(135deg, #409eff, #7c4dff);
        color: #fff;
        font-size: 28px;
        font-weight: 700;
    }

    .profile-name {
        margin: 12px 0 2px;
        font-size: 16px;
        color: #1f2d3d;
    }

    .profile-id {
        margin: 0;
        font-size: 12px;
        color: #909399;
    }

    .menu {
        width: 100%;
        margin-top: 14px;
        border-right: none;
    }

    .menu :deep(.el-menu-item) {
        border-radius: 8px;
    }

    .logout-btn {
        width: 100%;
        margin-top: 16px;
    }

    .main-content {
        flex: 1;
        min-width: 0;
    }

    .profile-card :deep(.el-card__body) {
        padding: 22px 24px;
    }

    .card-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-weight: 600;
        color: #1f2d3d;
    }

    .profile-form {
        max-width: 520px;
        margin-top: 18px;
    }

    .quick-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 14px;
        margin-top: 16px;
    }

    .quick-card {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 16px;
        color: inherit;
        text-decoration: none;
        background: #fff;
        border: 1px solid #ebeef5;
        border-radius: 12px;
        transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s;
    }

    .quick-card:hover {
        transform: translateY(-2px);
        border-color: #d9ecff;
        box-shadow: 0 8px 20px rgba(64, 158, 255, 0.1);
    }

    .quick-icon {
        font-size: 20px;
    }

    .quick-card strong {
        display: block;
        font-size: 14px;
        color: #1f2d3d;
    }

    .quick-card p {
        margin: 4px 0 0;
        font-size: 12px;
        line-height: 1.6;
        color: #909399;
    }

    @media (max-width: 900px) {
        .profile-layout {
            flex-direction: column;
        }

        .sidebar {
            width: 100%;
            box-sizing: border-box;
        }

        .quick-grid {
            grid-template-columns: 1fr;
        }
    }
</style>
