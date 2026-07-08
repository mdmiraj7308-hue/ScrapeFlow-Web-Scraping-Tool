import { motion } from 'framer-motion'
import type { JobStatus } from '../types'

interface JobProgressProps {
  completed: number
  total: number
  failed: number
  status: JobStatus
}

function statusLabel(status: JobStatus): string {
  switch (status) {
    case 'pending':
      return 'Queued…'
    case 'parsing':
      return 'Parsing input…'
    case 'scraping':
      return 'Scraping URLs…'
    case 'exporting':
      return 'Building export…'
    case 'completed':
      return 'Complete!'
    case 'failed':
      return 'Failed'
    default:
      return status
  }
}

export function JobProgress({ completed, total, failed, status }: JobProgressProps) {
  const progress = total > 0 ? (completed / total) * 100 : 0
  const circumference = 2 * Math.PI * 54
  const strokeDashoffset = circumference - (progress / 100) * circumference

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      className="ig-card mx-auto max-w-[470px] p-6"
    >
      <div className="flex items-center gap-6">
        <div className="relative h-28 w-28 shrink-0">
          <div className="ig-story-ring absolute inset-0">
            <div className="flex h-full w-full items-center justify-center rounded-full bg-white p-1">
              <svg className="h-full w-full -rotate-90" viewBox="0 0 120 120">
                <circle
                  cx="60"
                  cy="60"
                  r="54"
                  fill="none"
                  stroke="#efefef"
                  strokeWidth="6"
                />
                <motion.circle
                  cx="60"
                  cy="60"
                  r="54"
                  fill="none"
                  stroke="#0095f6"
                  strokeWidth="6"
                  strokeLinecap="round"
                  strokeDasharray={circumference}
                  initial={{ strokeDashoffset: circumference }}
                  animate={{ strokeDashoffset }}
                  transition={{ duration: 0.5, ease: 'easeOut' }}
                />
              </svg>
            </div>
          </div>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-xl font-bold text-[#262626]">
              {completed}
              <span className="text-base text-[#8e8e8e]">/{total || '—'}</span>
            </span>
            <span className="text-[10px] font-semibold uppercase tracking-wide text-[#8e8e8e]">
              scraped
            </span>
          </div>
        </div>

        <div className="flex-1">
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#0095f6]">
            {statusLabel(status)}
          </p>
          <p className="mb-2 text-3xl font-bold text-[#262626]">
            {Math.round(progress)}%
          </p>
          {failed > 0 && (
            <p className="text-sm font-medium text-[#ed4956]">{failed} failed</p>
          )}
          {status !== 'completed' && status !== 'failed' && (
            <div className="mt-3 h-1 overflow-hidden rounded-full bg-[#efefef]">
              <motion.div
                className="h-full bg-[#0095f6]"
                initial={{ width: 0 }}
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>
          )}
        </div>
      </div>
    </motion.div>
  )
}
