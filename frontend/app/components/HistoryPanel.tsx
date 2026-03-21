'use client';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Clock } from 'lucide-react';

interface HistoryPanelProps {
    isOpen: boolean;
    onClose: () => void;
    history: { question: string; answer: string }[];
    onSelect: (item: { question: string; answer: string }) => void;
}

export default function HistoryPanel({ isOpen, onClose, history, onSelect }: HistoryPanelProps) {
    return (
        <AnimatePresence>
            {isOpen && (
                <motion.aside
                    initial={{ x: -300, opacity: 0 }}
                    animate={{ x: 0, opacity: 1 }}
                    exit={{ x: -300, opacity: 0 }}
                    transition={{ type: 'spring', stiffness: 120, damping: 18 }}
                    className="fixed top-0 left-0 h-full w-72 bg-[#0b0b0b]/90 backdrop-blur-lg border-r border-gray-800 p-4 z-50 shadow-xl"
                >
                    <div className="flex justify-between items-center mb-4">
                        <h2 className="text-sm font-medium text-gray-300 flex items-center gap-1">
                            <Clock size={14} /> History
                        </h2>
                        <button onClick={onClose} className="text-gray-500 hover:text-gray-300">
                            <X size={16} />
                        </button>
                    </div>

                    <div className="overflow-y-auto max-h-[80vh] pr-2 space-y-3 scrollbar-thin scrollbar-thumb-gray-700 scrollbar-track-gray-900">
                        {history.length === 0 ? (
                            <p className="text-xs text-gray-500">No history yet.</p>
                        ) : (
                            history.map((item, i) => (
                                <motion.div
                                    key={i}
                                    whileHover={{ scale: 1.02 }}
                                    onClick={() => onSelect(item)}
                                    className="cursor-pointer border border-gray-800 rounded-lg p-3 hover:bg-gray-900/80 transition"
                                >
                                    <p className="text-xs text-gray-300 line-clamp-2">{item.question}</p>
                                    <p className="text-[10px] text-gray-500 mt-1 line-clamp-2">
                                        {item.answer || 'No answer yet'}
                                    </p>
                                </motion.div>
                            ))
                        )}
                    </div>
                </motion.aside>
            )}
        </AnimatePresence>
    );
}
