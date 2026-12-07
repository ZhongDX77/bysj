import request from './index'

export const parseApi = {
  parse: (data) => request.post('/parse', data),
}

export const generateApi = {
  dockerfile: (data) => request.post('/generate/dockerfile', data),
  compose: (data) => request.post('/generate/compose', data),
  optimize: (data) => request.post('/generate/optimize', data),
  getGeneration: (id) => request.get(`/generate/generations/${id}`),
}

export const executeApi = {
  status: () => request.get('/execute/status'),
  lint: (generationId) => request.post('/execute/lint', null, { params: { generation_id: generationId } }),
  build: (data) => request.post('/execute/build', data),
  run: (data) => request.post('/execute/run', data),
}

export const historyApi = {
  generations: (params) => request.get('/history/generations', { params }),
  tests: (params) => request.get('/history/tests', { params }),
  getTest: (id) => request.get(`/history/tests/${id}`),
  operations: (params) => request.get('/history/operations', { params }),
  stats: () => request.get('/history/stats'),
}

export const systemApi = {
  health: () => request.get('/system/health'),
  status: () => request.get('/system/status'),
  dashboard: () => request.get('/system/dashboard'),
  users: () => request.get('/system/users'),
  updateRole: (userId, role) => request.put(`/system/users/${userId}/role`, null, { params: { role } }),
  toggleActive: (userId, isActive) => request.put(`/system/users/${userId}/active`, null, { params: { is_active: isActive } }),
}
