// ============================================================
// 成就展示 API
// ------------------------------------------------------------
// 按与 A 确认的接口约定接入：
//   GET /api/achievements        （需登录，Authorization: Bearer <token>）
//   响应：{ code: 200, msg, data: { list: [...], stats?: {...} } }
//         也兼容 data 直接为数组
// 读取字段兼容下划线与驼峰命名，统一在 API 层归一化为页面使用的结构。
// ============================================================

import request from '../utils/request'
import { DEMO_ACHIEVEMENTS } from '../mock/achievement'

// 演示开关：后端成就接口就绪后改为 false
export const ACHIEVEMENT_DEMO_MODE = true

// A 提供的接口路径（如后端挂载路径不同，只改这里）
export const ACHIEVEMENTS_ENDPOINT = '/api/achievements'

const toCamelKey = (key) => key.replace(/_([a-z0-9])/g, (_, char) => char.toUpperCase())

const normalizeKeys = (value) => {
  if (Array.isArray(value)) return value.map(normalizeKeys)
  if (!value || typeof value !== 'object') return value
  const result = {}
  for (const [key, item] of Object.entries(value)) {
    result[toCamelKey(key)] = normalizeKeys(item)
  }
  return result
}

const parseUnlocked = (value) => {
  if (typeof value === 'boolean') return value
  if (typeof value === 'number') return value > 0
  if (typeof value === 'string') {
    const text = value.toLowerCase()
    if (['true', '1', 'unlocked', 'achieved', 'earned', 'yes', 'done'].includes(text)) return true
    if (['false', '0', 'locked', 'no', 'pending'].includes(text)) return false
  }
  return Boolean(value)
}

const normalizeAchievement = (raw) => {
  if (!raw || typeof raw !== 'object') return null
  const data = normalizeKeys(raw)
  const progress = data.progress && typeof data.progress === 'object' ? data.progress : {}
  const unlockValue =
    data.unlocked ??
    data.isUnlocked ??
    data.achieved ??
    data.isAchieved ??
    data.earned ??
    data.unlockStatus ??
    data.status
  const unlocked = parseUnlocked(unlockValue)
  const current = Number(
    data.progressCurrent ??
    data.current ??
    data.progressValue ??
    data.currentProgress ??
    progress.current ??
    progress.value ??
    progress.count ??
    (unlocked ? 1 : 0)
  )
  const target = Number(
    data.progressTarget ??
    data.target ??
    data.goal ??
    data.total ??
    data.need ??
    progress.target ??
    progress.total ??
    progress.goal ??
    1
  )

  return {
    ...data,
    id: data.id ?? data.achievementId ?? data.code ?? data.key ?? null,
    code: data.code ?? data.key ?? data.achievementCode ?? String(data.id ?? ''),
    name: data.name ?? data.title ?? data.achievementName ?? '未命名成就',
    description: data.description ?? data.desc ?? data.condition ?? data.requirement ?? '',
    icon: data.icon ?? data.iconUrl ?? data.badge ?? data.emoji ?? '🏅',
    category: data.category ?? data.type ?? data.group ?? '综合',
    tier: String(data.tier ?? data.level ?? data.rank ?? 'bronze').toLowerCase(),
    unlocked,
    unlockedAt: data.unlockedAt ?? data.unlockTime ?? data.achievedAt ?? data.unlockDate ?? '',
    progressCurrent: Number.isFinite(current) ? current : 0,
    progressTarget: Number.isFinite(target) && target > 0 ? target : 1,
    points: Number(data.points ?? data.rewardPoints ?? data.score ?? 0) || 0,
    rarity: data.rarity ?? data.rare ?? ''
  }
}

const computeStats = (list) => {
  const total = list.length
  const unlocked = list.filter((item) => item.unlocked).length
  const points = list.filter((item) => item.unlocked).reduce((sum, item) => sum + (Number(item.points) || 0), 0)
  return {
    total,
    unlocked,
    locked: total - unlocked,
    points,
    completionRate: total ? Math.round((unlocked / total) * 100) : 0
  }
}

const normalizePayload = (raw) => {
  let rawList = []
  let rawStats = null

  if (Array.isArray(raw)) {
    rawList = raw
  } else if (raw && typeof raw === 'object') {
    const base = normalizeKeys(raw)
    rawList =
      base.list ??
      base.items ??
      base.achievements ??
      base.records ??
      base.rows ??
      base.data ??
      []
    rawStats = base.stats ?? base.statistics ?? base.summary ?? null
  }

  const list = (Array.isArray(rawList) ? rawList : []).map(normalizeAchievement).filter(Boolean)
  const computed = computeStats(list)
  const stats = rawStats && typeof rawStats === 'object' ? normalizeKeys(rawStats) : {}

  return {
    list,
    stats: {
      total: Number(stats.totalCount ?? stats.total ?? stats.allCount ?? computed.total),
      unlocked: Number(stats.unlockedCount ?? stats.unlocked ?? stats.earnedCount ?? computed.unlocked),
      locked: Number(stats.lockedCount ?? stats.locked ?? computed.locked),
      points: Number(stats.totalPoints ?? stats.points ?? stats.score ?? computed.points),
      completionRate: Number(stats.completionRate ?? stats.rate ?? computed.completionRate)
    }
  }
}

const delay = (data, ms = 240) =>
  new Promise((resolve) => {
    const payload = JSON.parse(JSON.stringify(data))
    setTimeout(() => resolve({ code: 200, msg: 'ok', data: payload }), ms)
  })

export const getAchievementsApi = () => {
  const requestPromise = ACHIEVEMENT_DEMO_MODE
    ? delay({ list: DEMO_ACHIEVEMENTS })
    : request.get(ACHIEVEMENTS_ENDPOINT)

  return requestPromise.then((res) => {
    if (res && res.data !== undefined) {
      res.data = normalizePayload(res.data)
    }
    return res
  })
}
