// JavaScript source code
import request from '../utils/request'
import { normalizeTicket } from '../utils/ticket'

const normalizeTicketResponse = (promise) =>
  promise.then((res) => {
    if (res && res.data !== undefined && res.data !== null) {
      res.data = Array.isArray(res.data)
        ? res.data.map(normalizeTicket)
        : normalizeTicket(res.data)
    }
    return res
  })

export const getTicketListApi = (params) => normalizeTicketResponse(request.get('/api/tickets', { params }))
export const getTicketDetailApi = (id) => normalizeTicketResponse(request.get(`/api/tickets/${id}`))
export const createTicketApi = (data) => request.post('/api/tickets', data)
export const updateTicketApi = (id, data) => request.put(`/api/tickets/${id}`, data)
export const deleteTicketApi = (id) => request.delete(`/api/tickets/${id}`)
