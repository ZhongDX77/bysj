import request from './index'

export const authApi = {
  register: (data) => request.post('/auth/register', data),
  login: (data) => request.post('/auth/login', data),
  me: () => request.get('/auth/me'),
  changePassword: (oldPassword, newPassword) =>
    request.put('/auth/password', null, { params: { old_password: oldPassword, new_password: newPassword } }),
}
