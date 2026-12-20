import axios from 'axios'
import { ElMessage } from 'element-plus'

// ==========================================
// ?? ???????
// - false??????????????/???
// - true??????? Mock????????
// ??? localStorage.MEMOTICKET_USE_MOCK = '1' ???? Mock
const USE_MOCK = (() => {
  try {
    if (typeof localStorage !== 'undefined' && localStorage.getItem('MEMOTICKET_USE_MOCK') === '1') return true
  } catch (e) { /* ignore */ }
  return false
})()
// ==========================================

const request = axios.create({
  baseURL: 'http://127.0.0.1:5000',
  timeout: 8000
})

// ?????????? Token
request.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`
    }
    return config
  },
  error => Promise.reject(error)
)

// ?????
request.interceptors.response.use(
  response => {
    const res = response.data
    if (res && res.code !== undefined && res.code !== 200) {
      ElMessage.error(res.msg || '????')
      return Promise.reject(new Error(res.msg || 'Error'))
    }
    return res
  },
  error => {
    const msg = error?.response?.data?.msg || error.message || '????'
    ElMessage.error(msg)
    if (error?.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user_id')
      // ??????????
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login?redirect=' + encodeURIComponent(window.location.pathname + window.location.search)
      }
    }
    return Promise.reject(error)
  }
)

// ==========================================
// Mock ????? USE_MOCK=true ????
// ==========================================
if (USE_MOCK) {
  request.interceptors.request.use(config => {
    config.adapter = (cfg) => {
      return new Promise((resolve) => {
        let data = {};
        const url = cfg.url || '';
        const method = (cfg.method || 'get').toLowerCase();

        console.log(`[Mock??] ${method.toUpperCase()} ${url}`);

        if (url.includes('/api/login') && method === 'post') {
          data = { code: 200, msg: '????', user_id: 1, token: 'mock-token-123' };
        } else if (url.includes('/api/register') && method === 'post') {
          data = { code: 200, msg: '????' };
        } else if (url.includes('/api/interests') && method === 'get') {
          data = { code: 200, data: [
            { id: 1, name: '?????' }, { id: 2, name: '????' },
            { id: 3, name: '????' }, { id: 4, name: '????' }
          ]};
        } else if (url === '/api/tickets' && method === 'get') {
          data = { code: 200, data: [
            { id: 1, title: '??????', type: '??', rating: 5, eventDate: '2026-11-01', venue: '????' },
            { id: 2, title: '??????', type: '???', rating: 4, eventDate: '2026-11-10', venue: '???' }
          ]};
        } else if (url.match(/\/api\/tickets\/\d+/) && method === 'get') {
          data = { code: 200, data: {
            id: 1, title: '??????', type: '??', rating: 5,
            content: '?????????????', eventDate: '2026-11-01', venue: '????', interests: [1,4]
          }};
        } else if (url.match(/\/api\/tickets\/\d+/) && method === 'delete') {
          data = { code: 200, msg: '????' };
        } else if (url.includes('/api/tickets') && (method === 'post' || method === 'put')) {
          data = { code: 200, msg: '????', data: { id: 99, createTime: '2026-11-15 12:00:00' } };
        } else if (url.includes('/api/achievements') && method === 'get') {
          data = { code: 200, msg: '????', data: [
            { code: 'INTEREST_STARTER', name: '????', description: '???????', unlocked: true, unlockedAt: '2026-12-20 10:00:00' },
            { code: 'FIRST_TICKET', name: '????', description: '???????', unlocked: false, unlockedAt: null }
          ]};
        } else {
          data = { code: 200, msg: 'Mock????', data: {} };
        }

        setTimeout(() => {
          resolve({ data, status: 200, statusText: 'OK', headers: {}, config: cfg });
        }, 250);
      });
    };
    return config;
  });
}

export default request
