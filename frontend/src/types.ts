export type JobStatus =
  | 'pending'
  | 'parsing'
  | 'scraping'
  | 'exporting'
  | 'completed'
  | 'failed'

export type ExportFormat = 'xlsx' | 'pdf'

export type ScrapeStatus = 'success' | 'failed'

export interface ScrapeResult {
  url: string
  title: string | null
  description: string | null
  emails: string[]
  phones: string[]
  social_links: Record<string, string[]>
  main_text: string | null
  status: ScrapeStatus
  error: string | null
  scraped_at: string
}

export interface Job {
  job_id: string
  status: JobStatus
  total_urls: number
  completed_urls: number
  failed_urls: number
  export_format: string
  export_path: string | null
  error: string | null
  created_at: string
  updated_at: string
  results: ScrapeResult[]
}

export type WorkflowStep = 'upload' | 'scrape' | 'export'

export interface UploadMode {
  type: 'url' | 'file'
  url?: string
  file?: File
}
