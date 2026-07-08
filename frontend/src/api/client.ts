import axios from 'axios'
import type { ExportFormat, Job } from '../types'

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE,
  timeout: 60_000,
})

export async function scrapeUrl(url: string, exportFormat: ExportFormat): Promise<Job> {
  const form = new FormData()
  form.append('url', url)
  form.append('export_format', exportFormat)

  const { data } = await api.post<Job>('/api/scrape/url', form)
  return data
}

export async function scrapeFile(file: File, exportFormat: ExportFormat): Promise<Job> {
  const form = new FormData()
  form.append('file', file)
  form.append('export_format', exportFormat)

  const { data } = await api.post<Job>('/api/scrape/file', form)
  return data
}

export async function getJob(jobId: string): Promise<Job> {
  const { data } = await api.get<Job>(`/api/jobs/${jobId}`)
  return data
}

export function getDownloadUrl(jobId: string): string {
  return `${API_BASE}/api/jobs/${jobId}/download`
}

export async function healthCheck(): Promise<boolean> {
  try {
    await api.get('/api/health')
    return true
  } catch {
    return false
  }
}
