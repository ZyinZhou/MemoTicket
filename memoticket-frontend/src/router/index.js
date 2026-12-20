import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  // ???
  { path: '/', name: 'Home', component: () => import('../views/Home.vue') },
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
  { path: '/register', name: 'Register', component: () => import('../views/register.vue') },

  // ---------------- ???? ----------------
  {
    path: '/community',
    name: 'CommunityHome',
    component: () => import('../views/CommunityHome.vue'),
    meta: { title: '????' }
  },
  {
    path: '/community/feed',
    name: 'CommunityFeed',
    component: () => import('../views/CommunityFeed.vue'),
    meta: { title: '????' }
  },
  {
    path: '/share/create',
    name: 'ShareCreate',
    component: () => import('../views/ShareCreate.vue'),
    meta: { requiresAuth: true, title: '??????' }
  },
  {
    path: '/share/:id/edit',
    name: 'ShareEdit',
    component: () => import('../views/ShareCreate.vue'),
    meta: { requiresAuth: true, title: '??????' }
  },
  {
    path: '/share/:id',
    name: 'ShareDetail',
    component: () => import('../views/ShareDetail.vue'),
    meta: { title: '????' }
  },
  {
    path: '/my/shares',
    name: 'MyShares',
    component: () => import('../views/MyShares.vue'),
    meta: { requiresAuth: true, title: '????' }
  },

  // ?????????
  {
    path: '/achievements',
    name: 'Achievements',
    component: () => import('../views/Achievements.vue'),
    meta: { requiresAuth: true, title: '????' }
  },

  // ---------------- ?? ----------------
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('../views/profile.vue'),
    meta: { requiresAuth: true, title: '????' }
  },
  {
    path: '/tickets',
    name: 'TicketList',
    component: () => import('../views/TicketList.vue'),
    meta: { requiresAuth: true, title: '????' }
  },
  {
    path: '/ticket/:id',
    name: 'TicketDetail',
    component: () => import('../views/TicketDetail.vue'),
    meta: { requiresAuth: true, title: '????' }
  },
  {
    path: '/ticket/edit/:id?',
    name: 'TicketEdit',
    component: () => import('../views/TicketEdit.vue'),
    meta: { requiresAuth: true, title: '????' }
  },

  // ---------------- ??????? ----------------
  {
    path: '/teams',
    name: 'TeamUp',
    component: () => import('../views/TeamUp.vue'),
    meta: { title: '????' }
  },
  {
    path: '/recommendations',
    name: 'Recommendation',
    component: () => import('../views/Recommendation.vue'),
    meta: { title: '?????' }
  },

  // ???????????????
  { path: '/interests', redirect: '/community' },
  // ?? 404
  { path: '/:pathMatch(.*)*', redirect: '/community' }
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
  document.title = title ? `${title} ? MemoTicket` : 'MemoTicket ? ????'
})

export default router
