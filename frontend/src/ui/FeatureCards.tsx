import { motion } from 'framer-motion'
import { Layers, TableProperties, Zap } from 'lucide-react'

const features = [
  {
    icon: Layers,
    title: 'Bulk Ready',
    description: 'Upload CSV, Excel, or PDF files with hundreds of URLs at once.',
    color: 'text-[#e1306c]',
  },
  {
    icon: TableProperties,
    title: 'Structured Output',
    description: 'Get titles, emails, phones, and social links in clean Excel or PDF reports.',
    color: 'text-[#833ab4]',
  },
  {
    icon: Zap,
    title: 'Live Progress',
    description: 'Watch each URL scrape in real time with status updates and error tracking.',
    color: 'text-[#0095f6]',
  },
]

export function FeatureCards() {
  return (
    <section id="features" className="mx-auto max-w-[935px] px-4 py-12 sm:px-6">
      <div className="mb-8 text-center">
        <h2 className="mb-2 text-2xl font-bold text-white sm:text-3xl">
          Built for clarity
        </h2>
        <p className="text-white/80">
          Everything you need to turn messy web pages into actionable data.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        {features.map((feature, i) => {
          const Icon = feature.icon
          return (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.08 }}
              whileHover={{ y: -2, transition: { duration: 0.2 } }}
              className="ig-card p-5 transition-shadow hover:shadow-md"
            >
              <div className={`mb-3 inline-flex rounded-lg bg-[#fafafa] p-2.5 ${feature.color}`}>
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mb-1.5 text-sm font-bold text-[#262626]">{feature.title}</h3>
              <p className="text-xs leading-relaxed text-[#8e8e8e]">
                {feature.description}
              </p>
            </motion.div>
          )
        })}
      </div>
    </section>
  )
}
