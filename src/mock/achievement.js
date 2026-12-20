// ============================================================
// 成就展示 —— 本地演示数据
// ------------------------------------------------------------
// 后端 /api/achievements 接口就绪前，src/api/achievement.js 会从这里
// 取数据，保证页面可以直接演示。接口就绪后把 ACHIEVEMENT_DEMO_MODE
// 改为 false 即可切换到真实请求。
// ============================================================

export const DEMO_ACHIEVEMENTS = [
  {
    id: 1,
    code: 'first_share',
    name: '初次分享',
    description: '发布第一篇体验分享，迈出记录体验的第一步',
    icon: '✍️',
    category: '分享',
    tier: 'bronze',
    unlocked: true,
    unlockedAt: '2026-11-22 21:40:00',
    progressCurrent: 1,
    progressTarget: 1,
    points: 10
  },
  {
    id: 2,
    code: 'comment_10',
    name: '热心评论家',
    description: '在社区发表 10 条评论',
    icon: '💬',
    category: '互动',
    tier: 'bronze',
    unlocked: true,
    unlockedAt: '2026-11-24 15:20:00',
    progressCurrent: 10,
    progressTarget: 10,
    points: 10
  },
  {
    id: 3,
    code: 'interest_3',
    name: '兴趣探索者',
    description: '加入 3 个兴趣社区',
    icon: '🧭',
    category: '探索',
    tier: 'silver',
    unlocked: true,
    unlockedAt: '2026-11-26 09:10:00',
    progressCurrent: 3,
    progressTarget: 3,
    points: 20
  },
  {
    id: 4,
    code: 'share_5',
    name: '分享达人',
    description: '累计发布 5 篇体验分享',
    icon: '📝',
    category: '分享',
    tier: 'silver',
    unlocked: false,
    unlockedAt: '',
    progressCurrent: 3,
    progressTarget: 5,
    points: 30
  },
  {
    id: 5,
    code: 'ticket_5',
    name: '票根收藏家',
    description: '累计记录 5 张票根',
    icon: '🎫',
    category: '票根',
    tier: 'gold',
    unlocked: false,
    unlockedAt: '',
    progressCurrent: 2,
    progressTarget: 5,
    points: 50
  },
  {
    id: 6,
    code: 'like_50',
    name: '人气之星',
    description: '发布的分享累计获得 50 个赞',
    icon: '🌟',
    category: '互动',
    tier: 'gold',
    unlocked: false,
    unlockedAt: '',
    progressCurrent: 18,
    progressTarget: 50,
    points: 50
  },
  {
    id: 7,
    code: 'streak_7',
    name: '连续记录',
    description: '连续 7 天记录体验',
    icon: '🔥',
    category: '习惯',
    tier: 'silver',
    unlocked: false,
    unlockedAt: '',
    progressCurrent: 4,
    progressTarget: 7,
    points: 30
  },
  {
    id: 8,
    code: 'favorite_20',
    name: '社区新星',
    description: '发布的分享累计被收藏 20 次',
    icon: '💎',
    category: '荣誉',
    tier: 'platinum',
    unlocked: false,
    unlockedAt: '',
    progressCurrent: 6,
    progressTarget: 20,
    points: 100
  }
]
