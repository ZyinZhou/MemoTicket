// ============================================================
// 票根数据归一化工具
// ------------------------------------------------------------
// 兼容新旧票根布局：
//   - 新：{ id, title, type, rating, eventDate, venue, content, interests: [...] }
//   - 旧：ticket_name / event_date / place / note / interest_id / score 等
// 兴趣兼容：数组、JSON 字符串、逗号字符串、单个 id、{id, name} 对象。
// ============================================================

const toId = (value) => {
  if (value === null || value === undefined) return value
  const text = String(value).trim()
  if (text === '') return value
  const number = Number(text)
  return Number.isFinite(number) ? number : text
}

const parseInterestArray = (value) => {
  if (value === null || value === undefined) return []
  if (Array.isArray(value)) return value
  if (typeof value === 'string') {
    const text = value.trim()
    if (!text) return []
    if (text.startsWith('[')) {
      try {
        const parsed = JSON.parse(text)
        if (Array.isArray(parsed)) return parsed
      } catch {
        /* 不是 JSON，继续按逗号分隔处理 */
      }
    }
    return text.split(',').map((item) => item.trim()).filter(Boolean)
  }
  if (typeof value === 'object') return [value]
  return [value]
}

export const normalizeInterest = (item) => {
  if (item === null || item === undefined) return null
  if (typeof item === 'object') {
    const id = item.id ?? item.interest_id ?? item.interestId ?? item.value ?? item.key
    const name = item.name ?? item.title ?? item.label ?? item.interest_name ?? ''
    if (id === null || id === undefined) {
      if (!name) return null
      return { ...item, id: name, name }
    }
    return { ...item, id: toId(id), name }
  }
  if (typeof item === 'number') return { id: item, name: '' }
  const text = String(item).trim()
  if (!text) return null
  const id = toId(text)
  return { id, name: typeof id === 'string' ? id : '' }
}

export const normalizeInterests = (value) => {
  return parseInterestArray(value)
    .map(normalizeInterest)
    .filter(Boolean)
}

export const normalizeInterestList = (value) => {
  if (!Array.isArray(value)) return []
  return value.map(normalizeInterest).filter(Boolean)
}

const hasAnyKey = (raw, keys) => keys.some((key) => Object.prototype.hasOwnProperty.call(raw, key))

export const normalizeTicket = (raw) => {
  if (!raw || typeof raw !== 'object') return raw
  const data = { ...raw }
  const interestSource =
    data.interests ??
    data.interestIds ??
    data.interest_ids ??
    data.interest ??
    data.interest_id ??
    data.interestId ??
    null
  const interests = normalizeInterests(interestSource)
  const hasInterestData =
    hasAnyKey(raw, ['interests', 'interestIds', 'interest_ids', 'interest', 'interest_id', 'interestId']) ||
    interests.length > 0

  return {
    ...data,
    id: data.id ?? data.ticketId ?? data.ticket_id ?? data.ticketID,
    title: data.title ?? data.name ?? data.ticket_name ?? data.ticketName ?? '',
    type: data.type ?? data.category ?? data.ticket_type ?? data.ticketType ?? '',
    rating: Number(data.rating ?? data.score ?? 0) || 0,
    content: data.content ?? data.note ?? data.notes ?? data.description ?? '',
    eventDate: data.eventDate ?? data.event_date ?? data.date ?? data.eventDateStr ?? '',
    venue: data.venue ?? data.place ?? data.location ?? '',
    interests,
    hasInterestData
  }
}

const getInterestKey = (interest) => String(interest?.id ?? '')

export const mergeInterestOptions = (baseList = [], tickets = []) => {
  const options = []
  const indexMap = new Map()
  const add = (interest) => {
    const normalized = normalizeInterest(interest)
    if (!normalized) return
    const key = getInterestKey(normalized)
    if (indexMap.has(key)) {
      const existing = options[indexMap.get(key)]
      if (!existing.name && normalized.name) existing.name = normalized.name
      return
    }
    indexMap.set(key, options.length)
    options.push({ id: normalized.id, name: normalized.name || `兴趣 ${normalized.id}` })
  }

  normalizeInterestList(baseList).forEach(add)
  ;(Array.isArray(tickets) ? tickets : []).forEach((ticket) => {
    normalizeTicket(ticket)?.interests?.forEach(add)
  })
  return options
}

export const getTicketInterestIds = (ticket) => {
  const normalized = normalizeTicket(ticket) || {}
  return (normalized.interests || []).map((interest) => getInterestKey(interest)).filter(Boolean)
}

export const getTicketInterestNames = (ticket, interestList = []) => {
  const normalized = normalizeTicket(ticket) || {}
  const lookup = new Map()
  normalizeInterestList(interestList).forEach((interest) => {
    lookup.set(String(interest.id), interest.name)
  })

  return (normalized.interests || [])
    .map((interest) => {
      if (interest.name) return interest.name
      const found = lookup.get(String(interest.id)) || lookup.get(String(interest.name || ''))
      if (found) return found
      if (String(interest.id).startsWith('兴趣')) return String(interest.id)
      return `兴趣 ${interest.id}`
    })
    .filter(Boolean)
}

export const filterTicketsByInterest = (tickets = [], interestId, interestList = []) => {
  if (interestId === '' || interestId === null || interestId === undefined) return tickets
  const target = String(interestId)
  return tickets.filter((ticket) => {
    const ids = getTicketInterestIds(ticket)
    if (ids.includes(target)) return true
    // 兼容后端只返回兴趣名称、没有 id 的情况
    return getTicketInterestNames(ticket, interestList).some(
      (name) => String(name) === target || String(name).includes(target)
    )
  })
}
