// JavaScript source code
import request from '../utils/request'

export const getTicketListApi = (params) => request.get('/api/tickets', { params })
export const getTicketDetailApi = (id) => request.get(`/api/tickets/${id}`)
export const createTicketApi = (data) => request.post('/api/tickets', data)
export const updateTicketApi = (id, data) => request.put(`/api/tickets/${id}`, data)
export const deleteTicketApi = (id) => request.delete(`/api/tickets/${id}`)

export const getTicketFoldersApi = (userId) => request.get('/api/ticket-folders', { params: userId ? { userId } : {} })
export const createTicketFolderApi = (data) => request.post('/api/ticket-folders', data)
export const deleteTicketFolderApi = (folderName) => request.delete('/api/ticket-folders', { data: { folderName } })
export const updateTicketFolderVisibilityApi = (folderName, isPublic) =>
  request.put('/api/ticket-folders/visibility', { folderName, isPublic })
export const getTicketsInFolderApi = (folderName) =>
  request.get(`/api/ticket-folders/${encodeURIComponent(folderName)}/tickets`)
export const getPublicTicketsApi = (userId) =>
  request.get(`/api/users/${userId}/public-tickets`)
export const toggleTicketLikeApi = (ticketId) => request.post(`/api/tickets/${ticketId}/like`)
export const toggleTicketFolderLikeApi = (data) => request.post('/api/ticket-folders/like', data)
export const getTicketShowFeedApi = () => request.get('/api/ticket-show/feed')
