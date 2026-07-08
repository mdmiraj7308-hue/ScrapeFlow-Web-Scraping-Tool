import { motion } from 'framer-motion'

export function Hero() {
  return (
    <section className="relative overflow-hidden px-4 pb-10 pt-10 sm:px-6">
      <div className="relative mx-auto max-w-[935px] text-center">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <span className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/40 bg-white/20 px-4 py-1.5 text-sm font-medium text-white backdrop-blur-sm">
            <span className="h-2 w-2 rounded-full bg-white animate-pulse" />
            Web scraping made simple
          </span>

          <h1 className="mb-5 text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
            Where Data{' '}
            <span className="underline decoration-white/50 decoration-2 underline-offset-4">
              Speaks Clearly
            </span>
          </h1>

          <p className="mx-auto max-w-2xl text-lg text-white/90 sm:text-xl">
            Paste a link or drop a file. Get structured results — titles, contacts,
            social links, and full page content.
          </p>
        </motion.div>
      </div>
    </section>
  )
}
