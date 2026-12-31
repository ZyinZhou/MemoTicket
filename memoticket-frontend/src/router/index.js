import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  // 进入网站直接展示社区广场（首页）
  { path: '/', name: 'CommunityHome', component: () => import('../views/CommunityHome.vue'), meta: { title: '首页' } },
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
  { path: '/register', name: 'Register', component: () => import('../views/register.vue') },

  // ---------------- 兴趣社区 ----------------
  {
    path: '/community',
    redirect: '/'
  },
  {
    path: '/community/feed',
    name: 'CommunityFeed',
    component: () => import('../views/CommunityFeed.vue'),
    meta: { title: '社区动态' }
  },
  {
    path: '/share/create',
    name: 'ShareCreate',
    component: () => import('../views/ShareCreate.vue'),
    meta: { requiresAuth: true, title: '发布体验分享' }
  },
  {
    path: '/share/:id/edit',
    name: 'ShareEdit',
    component: () => import('../views/ShareCreate.vue'),
    meta: { requiresAuth: true, title: '编辑体验分享' }
  },
  {
    path: '/share/:id',
    name: 'ShareDetail',
    component: () => import('../views/ShareDetail.vue'),
    meta: { title: '分享详情' }
  },
  {
    path: '/my/shares',
    name: 'MyShares',
    component: () => import('../views/MyShares.vue'),
    meta: { requiresAuth: true, title: '我的分享' }
  },

  // ---------------- 用户中心 ----------------
  {
    path: '/my-home',
    name: 'MyHome',
    component: () => import('../views/MyHome.vue'),
    meta: { requiresAuth: true, title: '我的主页' }
  },
  {
    path: '/user/:id',
    name: 'UserHome',
    component: () => import('../views/UserHome.vue'),
    meta: { title: '用户主页' }
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('../views/profile.vue'),
    meta: { requiresAuth: true, title: '个人资料' }
  },
  {
    path: '/recent',
    name: 'RecentBrowse',
    component: () => import('../views/RecentBrowse.vue'),
    meta: { requiresAuth: true, title: '最近浏览' }
  },
  {
    path: '/messages',
    name: 'Messages',
    component: () => import('../views/Messages.vue'),
    meta: { requiresAuth: true, title: '消息' }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('../views/Settings.vue'),
    meta: { requiresAuth: true, title: '设置' }
  },
  {
    path: '/search',
    name: 'Search',
    component: () => import('../views/Search.vue'),
    meta: { title: '搜索' }
  },

  // ---------------- 成就 ----------------
  {
    path: '/achievements',
    name: 'Achievements',
    component: () => import('../views/Achievements.vue'),
    meta: { requiresAuth: true, title: '我的成就' }
  },

  // ---------------- 票夹 ----------------
  {
    path: '/ticket-show',
    name: 'TicketShow',
    component: () => import('../views/TicketShow.vue'),
    meta: { title: '票展' }
  },
  {
    path: '/tickets',
    name: 'TicketList',
    component: () => import('../views/TicketList.vue'),
    meta: { requiresAuth: true, title: '我的票夹' }
  },
  {
    path: '/ticket/:id',
    name: 'TicketDetail',
    component: () => import('../views/TicketDetail.vue'),
    meta: { title: '票根详情' }
  },
  {
    path: '/ticket/edit/:id?',
    name: 'TicketEdit',
    component: () => import('../views/TicketEdit.vue'),
    meta: { requiresAuth: true, title: '编辑票根' }
  },

  // ---------------- 组队活动 ----------------
  {
    path: '/teams',
    name: 'TeamUp',
    component: () => import('../views/TeamUp.vue'),
    meta: { title: '组队活动' }
  },

  // ---------------- 推荐避雷 ----------------
  {
    path: '/recommendations',
    name: 'Recommendation',
    component: () => import('../views/Recommendation.vue'),
    meta: { title: '推荐避雷' }
  },

  // ---------------- 兴趣广场（C 成员后续完善搜索/创建/加入退出与兴趣圈） ----------------
  {
    path: '/interests',
    name: 'InterestSquare',
    component: () => import('../views/InterestSquare.vue'),
    meta: { title: '兴趣广场' }
  },

  // 旧入口兼容
  { path: '/home', redirect: '/' },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    return savedPosition || { top: 0 }
  }
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next({ path: '/login', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

router.afterEach((to) => {
  const title = to.meta?.title
  document.title = title ? `${title} - MemoTicket` : 'MemoTicket'
})

export default router
