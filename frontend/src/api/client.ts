import axios from 'axios';
import { tokens } from '../auth/tokenStorage';

const API_URL = `${import.meta.env.VITE_API_URL ?? ''}/api/v1`;

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const access = tokens.getAccess();
  if (access) config.headers.Authorization = `Bearer ${access}`;
  return config;
});

api.interceptors.response.use(
  (resposta) => resposta,
  async (erro) => {
    const original = erro.config;
    const refresh = tokens.getRefresh();
    if (erro.response?.status === 401 && !original._tentou && refresh) {
      original._tentou = true;
      try {
        const { data } = await axios.post(`${API_URL}/auth/refresh/`, { refresh });
        tokens.set(data.access, refresh);
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        tokens.clear();
        window.location.href = '/login';
      }
    }
    return Promise.reject(erro);
  },
);