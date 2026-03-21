import { motion, AnimatePresence } from 'framer-motion';

interface Props {
    steps: string[];
}

export default function ThoughtProcess({ steps }: Props) {
    if (!steps?.length) return null;

    const lastIndex = steps.length - 1;

    return (
        <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.25 }}
            className="glass border border-white/10 rounded-xl p-3 md:p-4 mt-3"
        >
            <div className="text-[11px] uppercase tracking-[0.12em] text-gray-400 mb-2">Thinking…</div>
            <div className="space-y-1.5">
                <AnimatePresence initial={false}>
                    {steps.map((step, i) => (
                        <motion.div
                            key={i}
                            initial={{ opacity: 0, y: 4 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -4 }}
                            transition={{ duration: 0.25 }}
                            className="flex items-center gap-2 text-xs"
                        >
                            {i === lastIndex ? (
                                <span className="relative inline-flex h-2.5 w-2.5">
                                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-white/50"></span>
                                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-white/80"></span>
                                </span>
                            ) : (
                                <span className="inline-flex h-2 w-2 rounded-full bg-emerald-400/80" />
                            )}
                            <span className={i === lastIndex ? 'text-gray-50' : 'text-gray-300'}>{step}</span>
                        </motion.div>
                    ))}
                </AnimatePresence>
            </div>
        </motion.div>
    );
}
