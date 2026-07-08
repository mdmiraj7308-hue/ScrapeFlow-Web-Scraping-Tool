import axios from 'axios'
import { AnimatePresence, motion } from 'framer-motion'
import { AlertCircle } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { getJob, scrapeFile, scrapeUrl } from './api/client'
import type { ExportFormat, Job, JobStatus } from './types'
import { FeatureCards } from './ui/FeatureCards'
import { Hero } from './ui/Hero'
import { JobProgress } from './ui/JobProgress'
import { Navbar } from './ui/Navbar'
import { ResultsTable } from './ui/ResultsTable'
import { UploadZone } from './ui/UploadZone'
import { WorkflowSteps } from './ui/WorkflowSteps'

const POLL_INTERVAL_MS = 1500

const ACTIVE_STATUSES: JobStatus[] = [
  'pending',
  'parsing',
  'scraping',
  'exporting',
]

function App() {
  const [mode, setMode] = useState<'url' | 'file'>('url')
  const [url, setUrl] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [exportFormat, setExportFormat] = useState<ExportFormat>('xlsx')
  const [job, setJob] = useState<Job | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const hasStarted = job !== null
  const isActive = job !== null && ACTIVE_STATUSES.includes(job.status)
  const isComplete = job?.status === 'completed'
  const isFailed = job?.status === 'failed'

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const pollJob = useCallback(
    async (jobId: string) => {
      try {
        const updated = await getJob(jobId)
        setJob(updated)

        if (updated.status === 'completed' || updated.status === 'failed') {
          stopPolling()
        }
      } catch {
        stopPolling()
        setError('Lost connection to the server. Please refresh and try again.')
      }
    },
    [stopPolling],
  )

  const startPolling = useCallback(
    (jobId: string) => {
      stopPolling()
      pollRef.current = setInterval(() => {
        void pollJob(jobId)
      }, POLL_INTERVAL_MS)
    },
    [pollJob, stopPolling],
  )

  useEffect(() => {
    return () => stopPolling()
  }, [stopPolling])

  const handleSubmit = async () => {
    setError(null)
    setIsSubmitting(true)

    try {
      let newJob: Job

      if (mode === 'url') {
        if (!url.trim()) return
        newJob = await scrapeUrl(url.trim(), exportFormat)
      } else {
        if (!file) return
        newJob = await scrapeFile(file, exportFormat)
      }

      setJob(newJob)
      startPolling(newJob.job_id)
    } catch (err) {
      if (axios.isAxiosError(err)) {
        const detail = err.response?.data?.detail
        setError(
          typeof detail === 'string'
            ? detail
            : 'Request failed. Is the backend running on port 8000?',
        )
      } else {
        setError(
          err instanceof Error
            ? err.message
            : 'Something went wrong. Is the backend running on port 8000?',
        )
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleReset = () => {
    stopPolling()
    setJob(null)
    setError(null)
    setUrl('')
    setFile(null)
  }

  return (
    <div className="ig-gradient-bg min-h-screen">
      <Navbar />
      <Hero />

      <WorkflowSteps status={job?.status ?? null} hasStarted={hasStarted} />

      {!hasStarted || isFailed ? (
        <UploadZone
          url={url}
          onUrlChange={setUrl}
          file={file}
          onFileChange={setFile}
          exportFormat={exportFormat}
          onExportFormatChange={setExportFormat}
          onSubmit={handleSubmit}
          isSubmitting={isSubmitting}
          mode={mode}
          onModeChange={setMode}
        />
      ) : null}

      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="mx-auto mb-6 flex max-w-[470px] items-center gap-3 rounded-lg border border-[#ed4956]/30 bg-white px-4 py-3 text-sm text-[#ed4956] shadow-sm"
          >
            <AlertCircle className="h-5 w-5 shrink-0" />
            {error}
          </motion.div>
        )}
      </AnimatePresence>

      {(hasStarted || isActive) && job && (
        <motion.section
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="mx-auto max-w-[935px] space-y-4 px-4 py-6 pb-10 sm:px-6"
        >
          <JobProgress
            completed={job.completed_urls}
            total={job.total_urls}
            failed={job.failed_urls}
            status={job.status}
          />

          <ResultsTable
            results={job.results}
            isLoading={isActive}
            isComplete={isComplete}
            jobId={job.job_id}
            exportFormat={exportFormat}
          />

          {job.error && (
            <div className="ig-card mx-auto max-w-[470px] px-4 py-3 text-sm text-[#ed4956]">
              {job.error}
            </div>
          )}

          {(isComplete || isFailed) && (
            <div className="flex justify-center pb-4">
              <button
                type="button"
                onClick={handleReset}
                className="ig-btn-secondary px-6 py-2.5 text-sm"
              >
                Start new scrape
              </button>
            </div>
          )}
        </motion.section>
      )}

      {!hasStarted && <FeatureCards />}

      <footer className="py-8 text-center text-sm text-white/70">
        <p>
          Respect website terms of service and robots.txt. For educational and legitimate business use only.
        </p>
      </footer>
    </div>
  )
}

export default App
