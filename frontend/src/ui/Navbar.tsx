import { motion } from 'framer-motion'
import { Globe, Plus, Sparkles } from 'lucide-react'

export function Navbar() {
  return (
    <motion.nav
      initial={{ opacity: 0, y: -12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="sticky top-0 z-50 border-b border-[#dbdbdb] bg-white"
    >
      <div className="mx-auto flex max-w-[935px] items-center justify-between px-4 py-3 sm:px-6">
        <div className="flex items-center gap-2">
          <div className="ig-story-ring">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-white">
              <Globe className="h-4 w-4 text-[#e1306c]" />
            </div>
          </div>
          <span className="text-xl font-semibold tracking-tight text-[#262626]">
            ScrapeFlow
          </span>
        </div>

        <div className="hidden items-center gap-8 md:flex">
          <a
            href="#how-it-works"
            className="text-sm font-medium text-[#262626] transition-colors hover:text-[#8e8e8e]"
          >
            How it works
          </a>
          <a
            href="#features"
            className="text-sm font-medium text-[#262626] transition-colors hover:text-[#8e8e8e]"
          >
            Features
          </a>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            className="hidden rounded-lg p-2 text-[#262626] hover:bg-[#fafafa] sm:block"
            aria-label="Create"
          >
            <Plus className="h-6 w-6" />
          </button>
          <motion.a
            href="#upload"
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="ig-btn-primary flex items-center gap-1.5 px-4 py-1.5 text-sm"
          >
            <Sparkles className="h-4 w-4" />
            Get Started
          </motion.a>
        </div>
      </div>
    </motion.nav>
  )
}
