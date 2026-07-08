import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type SortingState,
} from '@tanstack/react-table'
import { motion } from 'framer-motion'
import {
  ArrowUpDown,
  CheckCircle2,
  ChevronDown,
  Download,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  XCircle,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { getDownloadUrl } from '../api/client'
import type { ExportFormat, ScrapeResult } from '../types'

const columnHelper = createColumnHelper<ScrapeResult>()

function empty(value: string | null | undefined): string {
  return value?.trim() ? value : '—'
}

function emptyList(values: string[]): string {
  return values.length > 0 ? values.join(', ') : '—'
}

function formatSocialLinks(links: Record<string, string[] | string>): string {
  const entries = Object.entries(links)
  if (entries.length === 0) return '—'

  return entries
    .flatMap(([platform, urls]) => {
      const list = Array.isArray(urls) ? urls : [urls]
      return list.map((url) => `${platform}: ${url}`)
    })
    .join(', ')
}

function SocialLinksList({ links }: { links: Record<string, string[] | string> }) {
  const entries = Object.entries(links)
  if (entries.length === 0) {
    return <span className="text-[#8e8e8e]">—</span>
  }

  return (
    <ul className="space-y-1.5">
      {entries.flatMap(([platform, urls]) => {
        const list = Array.isArray(urls) ? urls : [urls]
        return list.map((url) => (
          <li key={`${platform}-${url}`}>
            <a
              href={url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-sm text-[#0095f6] hover:underline"
            >
              <span className="font-semibold capitalize">{platform}</span>
              <span className="truncate text-[#262626]">{url}</span>
              <ExternalLink className="h-3 w-3 shrink-0" />
            </a>
          </li>
        ))
      })}
    </ul>
  )
}

interface ResultsTableProps {
  results: ScrapeResult[]
  isLoading?: boolean
  isComplete?: boolean
  jobId?: string
  exportFormat?: ExportFormat
}

export function ResultsTable({
  results,
  isLoading,
  isComplete,
  jobId,
  exportFormat = 'xlsx',
}: ResultsTableProps) {
  const [sorting, setSorting] = useState<SortingState>([])
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  const columns = useMemo(
    () => [
      columnHelper.accessor('status', {
        header: 'Status',
        cell: (info) => {
          const ok = info.getValue() === 'success'
          return (
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${
                ok
                  ? 'bg-[#0095f6]/10 text-[#0095f6]'
                  : 'bg-[#ed4956]/10 text-[#ed4956]'
              }`}
            >
              {ok ? <CheckCircle2 className="h-3 w-3" /> : <XCircle className="h-3 w-3" />}
              {info.getValue()}
            </span>
          )
        },
      }),
      columnHelper.accessor('url', {
        header: 'URL',
        cell: (info) => (
          <a
            href={info.getValue()}
            target="_blank"
            rel="noopener noreferrer"
            className="group inline-flex max-w-[160px] items-center gap-1 truncate text-[#0095f6] hover:underline"
          >
            <span className="truncate">{info.getValue()}</span>
            <ExternalLink className="h-3 w-3 shrink-0 opacity-0 group-hover:opacity-100" />
          </a>
        ),
      }),
      columnHelper.accessor('title', {
        header: 'Title',
        cell: (info) => (
          <span className="block max-w-[140px] truncate text-[#262626]">
            {empty(info.getValue())}
          </span>
        ),
      }),
      columnHelper.accessor('emails', {
        header: 'Emails',
        cell: (info) => (
          <span className="text-sm text-[#262626]">{emptyList(info.getValue())}</span>
        ),
      }),
      columnHelper.accessor('phones', {
        header: 'Phones',
        cell: (info) => (
          <span className="text-sm text-[#262626]">{emptyList(info.getValue())}</span>
        ),
      }),
      columnHelper.accessor('social_links', {
        header: 'Social',
        cell: (info) => (
          <span className="block max-w-[140px] truncate text-sm text-[#262626]">
            {formatSocialLinks(info.getValue())}
          </span>
        ),
      }),
      columnHelper.accessor('error', {
        header: 'Error',
        cell: (info) => (
          <span className="block max-w-[120px] truncate text-sm text-[#ed4956]">
            {info.getValue() ?? '—'}
          </span>
        ),
      }),
    ],
    [],
  )

  const table = useReactTable({
    data: results,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })

  if (results.length === 0 && !isLoading) {
    return null
  }

  const downloadUrl = jobId ? getDownloadUrl(jobId) : null
  const downloadLabel = exportFormat === 'xlsx' ? 'Excel' : 'PDF'
  const DownloadIcon = exportFormat === 'xlsx' ? FileSpreadsheet : FileText

  const toggleExpanded = (url: string) => {
    setExpanded((prev) => ({ ...prev, [url]: !prev[url] }))
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      className="ig-card mx-auto w-full max-w-[935px] overflow-hidden"
    >
      <div className="border-b border-[#efefef] px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-bold text-[#262626]">Results Preview</h3>
            <p className="text-xs text-[#8e8e8e]">
              {results.length} row{results.length !== 1 ? 's' : ''} scraped
              {isComplete ? ' · ready to download' : ''}
            </p>
          </div>
          {isComplete && downloadUrl && (
            <motion.a
              href={downloadUrl}
              download
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className="ig-btn-primary flex items-center gap-1.5 px-4 py-2 text-sm"
            >
              <Download className="h-4 w-4" />
              Download {downloadLabel}
            </motion.a>
          )}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[800px] text-left text-sm">
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id} className="border-b border-[#efefef] bg-[#fafafa]">
                {headerGroup.headers.map((header) => (
                  <th
                    key={header.id}
                    className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]"
                  >
                    {header.isPlaceholder ? null : (
                      <button
                        type="button"
                        className="flex items-center gap-1 hover:text-[#262626]"
                        onClick={header.column.getToggleSortingHandler()}
                      >
                        {flexRender(header.column.columnDef.header, header.getContext())}
                        <ArrowUpDown className="h-3 w-3" />
                      </button>
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {isLoading && results.length === 0
              ? Array.from({ length: 3 }).map((_, i) => (
                  <tr key={i} className="border-b border-[#efefef]">
                    {columns.map((_, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 animate-pulse rounded bg-[#efefef]" />
                      </td>
                    ))}
                  </tr>
                ))
              : table.getRowModel().rows.map((row) => (
                  <tr
                    key={row.id}
                    className="border-b border-[#efefef] transition-colors hover:bg-[#fafafa]"
                  >
                    {row.getVisibleCells().map((cell) => (
                      <td key={cell.id} className="px-4 py-3">
                        {flexRender(cell.column.columnDef.cell, cell.getContext())}
                      </td>
                    ))}
                  </tr>
                ))}
          </tbody>
        </table>

        {results.length === 0 && isLoading && (
          <p className="p-6 text-center text-sm text-[#8e8e8e]">Waiting for first results…</p>
        )}
      </div>

      {results.length > 0 && (
        <div className="space-y-3 border-t border-[#efefef] bg-[#fafafa] p-5">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
            Detailed Content
          </h4>

          {results.map((result, index) => {
            const isOpen = expanded[result.url] ?? index === 0
            return (
              <div
                key={result.url}
                className="overflow-hidden rounded-lg border border-[#dbdbdb] bg-white"
              >
                <button
                  type="button"
                  onClick={() => toggleExpanded(result.url)}
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-[#fafafa]"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-bold text-[#262626]">
                      {index + 1}. {result.title || result.url}
                    </p>
                    <p className="truncate text-xs text-[#8e8e8e]">{result.url}</p>
                  </div>
                  <ChevronDown
                    className={`h-4 w-4 shrink-0 text-[#8e8e8e] transition-transform ${
                      isOpen ? 'rotate-180' : ''
                    }`}
                  />
                </button>

                {isOpen && (
                  <div className="space-y-4 border-t border-[#efefef] px-4 py-4 text-sm">
                    <div>
                      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                        Status
                      </p>
                      <p className="text-[#262626]">{result.status}</p>
                    </div>

                    <div>
                      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                        Title
                      </p>
                      <p className="text-[#262626]">{empty(result.title)}</p>
                    </div>

                    <div>
                      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                        Description
                      </p>
                      <p className="text-[#262626]">{empty(result.description)}</p>
                    </div>

                    <div className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                          Emails
                        </p>
                        <p className="text-[#262626]">{emptyList(result.emails)}</p>
                      </div>
                      <div>
                        <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                          Phones
                        </p>
                        <p className="text-[#262626]">{emptyList(result.phones)}</p>
                      </div>
                    </div>

                    <div>
                      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                        Social Links
                      </p>
                      <SocialLinksList links={result.social_links} />
                    </div>

                    <div>
                      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                        Main Text
                      </p>
                      {result.main_text ? (
                        <div className="max-h-96 overflow-y-auto rounded-lg border border-[#dbdbdb] bg-[#fafafa] p-4">
                          <p className="whitespace-pre-wrap text-sm leading-relaxed text-[#262626]">
                            {result.main_text}
                          </p>
                        </div>
                      ) : (
                        <p className="text-[#8e8e8e]">—</p>
                      )}
                    </div>

                    {result.error && (
                      <div>
                        <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-[#8e8e8e]">
                          Error
                        </p>
                        <p className="text-[#ed4956]">{result.error}</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      {isComplete && downloadUrl && (
        <div className="flex items-center justify-between gap-4 border-t border-[#efefef] bg-white px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#0095f6]/10">
              <DownloadIcon className="h-4 w-4 text-[#0095f6]" />
            </div>
            <div>
              <p className="text-sm font-bold text-[#262626]">Export ready</p>
              <p className="text-xs text-[#8e8e8e]">Download your full report</p>
            </div>
          </div>
          <motion.a
            href={downloadUrl}
            download
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="ig-btn-primary flex items-center gap-1.5 px-4 py-2 text-sm"
          >
            <Download className="h-4 w-4" />
            Download {downloadLabel}
          </motion.a>
        </div>
      )}
    </motion.div>
  )
}
