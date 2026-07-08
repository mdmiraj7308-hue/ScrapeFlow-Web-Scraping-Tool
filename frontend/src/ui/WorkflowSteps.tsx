import { motion } from 'framer-motion'
import { Check, Download, Globe, Upload } from 'lucide-react'
import type { JobStatus, WorkflowStep } from '../types'

const STEPS: { id: WorkflowStep; label: string; icon: typeof Upload }[] = [
  { id: 'upload', label: 'Upload', icon: Upload },
  { id: 'scrape', label: 'Scrape', icon: Globe },
  { id: 'export', label: 'Export', icon: Download },
]

function resolveActiveStep(status: JobStatus | null, hasStarted: boolean): WorkflowStep {
  if (!hasStarted || !status) return 'upload'
  if (status === 'pending' || status === 'parsing') return 'upload'
  if (status === 'scraping') return 'scrape'
  return 'export'
}

function isStepComplete(step: WorkflowStep, activeStep: WorkflowStep, status: JobStatus | null): boolean {
  const order: WorkflowStep[] = ['upload', 'scrape', 'export']
  const stepIndex = order.indexOf(step)
  const activeIndex = order.indexOf(activeStep)

  if (status === 'completed') return true
  if (status === 'failed' && stepIndex < activeIndex) return true
  return stepIndex < activeIndex
}

interface WorkflowStepsProps {
  status: JobStatus | null
  hasStarted: boolean
}

export function WorkflowSteps({ status, hasStarted }: WorkflowStepsProps) {
  const activeStep = resolveActiveStep(status, hasStarted)

  return (
    <section id="how-it-works" className="mx-auto max-w-[935px] px-4 py-6 sm:px-6">
      <div className="ig-card px-6 py-5">
        <div className="flex items-center justify-between">
          {STEPS.map((step, index) => {
            const Icon = step.icon
            const isActive = step.id === activeStep && status !== 'completed'
            const isComplete = isStepComplete(step.id, activeStep, status)
            const isLast = index === STEPS.length - 1

            return (
              <div key={step.id} className="flex flex-1 items-center">
                <div className="flex flex-col items-center gap-2">
                  {isComplete || isActive ? (
                    <div className="ig-story-ring">
                      <div className="flex h-11 w-11 items-center justify-center rounded-full bg-white">
                        {isComplete ? (
                          <Check className="h-5 w-5 text-[#0095f6]" />
                        ) : (
                          <Icon className="h-5 w-5 text-[#e1306c]" />
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="flex h-11 w-11 items-center justify-center rounded-full border border-[#dbdbdb] bg-[#fafafa] text-[#8e8e8e]">
                      <Icon className="h-5 w-5" />
                    </div>
                  )}
                  <span
                    className={`text-xs font-semibold sm:text-sm ${
                      isActive || isComplete ? 'text-[#262626]' : 'text-[#8e8e8e]'
                    }`}
                  >
                    {step.label}
                  </span>
                </div>

                {!isLast && (
                  <div className="mx-2 mb-6 h-0.5 flex-1 overflow-hidden rounded-full bg-[#efefef]">
                    <motion.div
                      className="h-full bg-[#0095f6]"
                      initial={{ width: '0%' }}
                      animate={{
                        width: isComplete ? '100%' : isActive ? '50%' : '0%',
                      }}
                      transition={{ duration: 0.5 }}
                    />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
