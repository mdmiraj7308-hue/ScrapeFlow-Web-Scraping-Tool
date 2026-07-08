import { motion, AnimatePresence } from 'framer-motion'
import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import {
  FileSpreadsheet,
  FileText,
  Globe,
  Link2,
  Upload,
  X,
} from 'lucide-react'
import type { ExportFormat } from '../types'

const ACCEPTED_TYPES = {
  'text/csv': ['.csv'],
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
  'application/pdf': ['.pdf'],
}

interface UploadZoneProps {
  url: string
  onUrlChange: (url: string) => void
  file: File | null
  onFileChange: (file: File | null) => void
  exportFormat: ExportFormat
  onExportFormatChange: (format: ExportFormat) => void
  onSubmit: () => void
  isSubmitting: boolean
  mode: 'url' | 'file'
  onModeChange: (mode: 'url' | 'file') => void
}

export function UploadZone({
  url,
  onUrlChange,
  file,
  onFileChange,
  exportFormat,
  onExportFormatChange,
  onSubmit,
  isSubmitting,
  mode,
  onModeChange,
}: UploadZoneProps) {
  const [isDragActive, setIsDragActive] = useState(false)

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileChange(acceptedFiles[0])
        onModeChange('file')
      }
      setIsDragActive(false)
    },
    [onFileChange, onModeChange],
  )

  const { getRootProps, getInputProps, isDragActive: dropzoneActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxFiles: 1,
    onDragEnter: () => setIsDragActive(true),
    onDragLeave: () => setIsDragActive(false),
    disabled: isSubmitting,
  })

  const canSubmit =
    !isSubmitting && (mode === 'url' ? url.trim().length > 0 : file !== null)

  return (
    <section id="upload" className="mx-auto max-w-[470px] px-4 pb-8 sm:px-6">
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.15 }}
        className="ig-card p-6 sm:p-8"
      >
        <div className="mb-6 flex rounded-lg border border-[#dbdbdb] bg-[#fafafa] p-1">
          {(['url', 'file'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => onModeChange(tab)}
              disabled={isSubmitting}
              className={`flex-1 rounded-md py-2 text-sm font-semibold transition-all ${
                mode === tab
                  ? 'bg-white text-[#262626] shadow-sm'
                  : 'text-[#8e8e8e] hover:text-[#262626]'
              }`}
            >
              {tab === 'url' ? 'Single URL' : 'Bulk File'}
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          {mode === 'url' ? (
            <motion.div
              key="url"
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 8 }}
              className="mb-6"
            >
              <label htmlFor="url-input" className="mb-2 block text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                Website URL
              </label>
              <div className="ig-input-icon-wrap">
                <Globe className="h-4 w-4 shrink-0 text-[#8e8e8e]" aria-hidden />
                <input
                  id="url-input"
                  type="url"
                  value={url}
                  onChange={(e) => onUrlChange(e.target.value)}
                  placeholder="https://example.com"
                  disabled={isSubmitting}
                />
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="file"
              initial={{ opacity: 0, x: 8 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -8 }}
              className="mb-6"
            >
              <div {...getRootProps()}>
                <input {...getInputProps()} />
                <motion.div
                  animate={{
                    scale: dropzoneActive || isDragActive ? 1.01 : 1,
                    borderColor: dropzoneActive ? '#0095f6' : '#dbdbdb',
                  }}
                  className="relative cursor-pointer rounded-lg border-2 border-dashed bg-[#fafafa] px-6 py-10 text-center transition-colors hover:border-[#a8a8a8] hover:bg-white"
                >
                  <Upload className="mx-auto mb-3 h-10 w-10 text-[#0095f6]" />
                  <p className="mb-1 text-sm font-semibold text-[#262626]">
                    Drag & Drop or Click to Upload
                  </p>
                  <p className="mb-4 text-xs text-[#8e8e8e]">
                    CSV, Excel, or PDF with URL lists
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {['CSV', 'XLSX', 'PDF'].map((badge) => (
                      <span
                        key={badge}
                        className="rounded-md border border-[#dbdbdb] bg-white px-2.5 py-1 text-xs font-medium text-[#8e8e8e]"
                      >
                        {badge}
                      </span>
                    ))}
                  </div>
                </motion.div>
              </div>

              {file && (
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="mt-4 flex items-center justify-between rounded-lg border border-[#dbdbdb] bg-[#fafafa] px-4 py-3"
                >
                  <div className="flex items-center gap-3">
                    <FileSpreadsheet className="h-5 w-5 text-[#0095f6]" />
                    <div>
                      <p className="text-sm font-semibold text-[#262626]">{file.name}</p>
                      <p className="text-xs text-[#8e8e8e]">
                        {(file.size / 1024).toFixed(1)} KB
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onFileChange(null)}
                    disabled={isSubmitting}
                    className="rounded-lg p-1.5 text-[#8e8e8e] transition-colors hover:bg-white hover:text-[#262626]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </motion.div>
              )}

              <p className="mt-3 text-xs text-[#8e8e8e]">
                PDF URL extraction is best-effort — ensure URLs are clearly visible.
              </p>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="mb-6">
          <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
            Export format
          </label>
          <div className="flex gap-2">
            {(['xlsx', 'pdf'] as const).map((fmt) => (
              <button
                key={fmt}
                type="button"
                onClick={() => onExportFormatChange(fmt)}
                disabled={isSubmitting}
                className={`flex flex-1 items-center justify-center gap-2 rounded-lg border py-2.5 text-sm font-semibold transition-all ${
                  exportFormat === fmt
                    ? 'border-[#0095f6] bg-[#0095f6]/5 text-[#0095f6]'
                    : 'border-[#dbdbdb] bg-white text-[#8e8e8e] hover:border-[#a8a8a8] hover:text-[#262626]'
                }`}
              >
                {fmt === 'xlsx' ? (
                  <FileSpreadsheet className="h-4 w-4" />
                ) : (
                  <FileText className="h-4 w-4" />
                )}
                {fmt === 'xlsx' ? 'Excel' : 'PDF'}
              </button>
            ))}
          </div>
        </div>

        <motion.button
          type="button"
          onClick={onSubmit}
          disabled={!canSubmit}
          whileHover={canSubmit ? { scale: 1.01 } : {}}
          whileTap={canSubmit ? { scale: 0.99 } : {}}
          className="ig-btn-primary flex w-full items-center justify-center gap-2 py-3 text-sm"
        >
          {isSubmitting ? (
            <>
              <motion.span
                className="h-4 w-4 rounded-full border-2 border-white/30 border-t-white"
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              />
              Starting…
            </>
          ) : (
            <>
              <Link2 className="h-4 w-4" />
              Start Scraping
            </>
          )}
        </motion.button>
      </motion.div>
    </section>
  )
}
