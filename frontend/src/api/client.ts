import axios from 'axios';

const api = axios.create({ baseURL: '/api', timeout: 300000 });

export function apiError(e: unknown, fallback: string): string {
  if (axios.isAxiosError(e)) {
    const d = (e.response?.data as { detail?: string } | undefined)?.detail;
    if (d) return d;
    if (e.code === 'ECONNABORTED') return 'The request timed out. Analysis of many photos can take a while — try again, or analyse fewer photos at a time.';
    return `${fallback} (${e.message})`;
  }
  return fallback;
}

export const inspectionsApi = {
  stats: () => api.get('/inspections/stats').then(r => r.data),
  list: (search = '', status = '') => api.get('/inspections', { params: { search, status } }).then(r => r.data),
  get: (id: number) => api.get(`/inspections/${id}`).then(r => r.data),
  create: (payload: object) => api.post('/inspections', payload).then(r => r.data),
  remove: (id: number) => api.delete(`/inspections/${id}`),
  uploadImages: (id: number, files: File[], metadatas: { area: string; notes: string }[]) => {
    const fd = new FormData();
    files.forEach(f => fd.append('files', f));
    fd.append('metadatas', JSON.stringify(metadatas));
    return api.post(`/inspections/${id}/images`, fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data);
  },
  analyze: (id: number, force = false) => api.post(`/inspections/${id}/analyze`, null, { params: { force } }).then(r => r.data),
  reportUrl: (id: number, regenerate = false) => `/api/inspections/${id}/report/download?regenerate=${regenerate}`,
};

export const referencesApi = {
  list: () => api.get('/references').then(r => r.data),
  upload: (file: File) => {
    const fd = new FormData(); fd.append('file', file);
    return api.post('/references/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data);
  },
  remove: (id: number) => api.delete(`/references/${id}`),
  search: (q: string) => api.get('/references/search', { params: { q } }).then(r => r.data),
};

export const configApi = {
  status: () => api.get('/config/status').then(r => r.data),
  health: () => api.get('/health').then(r => r.data),
};

export default api;
