const KEY = 'memoticket_browse_history'
const LIMIT = 50

function read() {
  try {
    const arr = JSON.parse(localStorage.getItem(KEY) || '[]')
    return Array.isArray(arr) ? arr : []
  } catch {
    return []
  }
}

function write(list) {
  localStorage.setItem(KEY, JSON.stringify(list.slice(0, LIMIT)))
}

export function addBrowseHistory(item) {
  if (!item || !item.id || !item.type) return
  const list = read().filter((x) => !(x.type === item.type && String(x.id) === String(item.id)))
  list.unshift({
    type: item.type,
    id: item.id,
    title: item.title || '',
    summary: item.summary || '',
    interestName: item.interestName || '',
    shareType: item.shareType ?? null,
    viewedAt: new Date().toISOString()
  })
  write(list)
}

export function getBrowseHistory() {
  return read()
}

export function clearBrowseHistory() {
  localStorage.removeItem(KEY)
}
