'use client';
import { motion } from 'framer-motion';

interface NavbarProps {
    isThinking: boolean;
}

export default function Navbar({ isThinking }: NavbarProps) {
    return (
        <nav className="fixed top-0 left-0 w-full bg-[#0b0b0b]/80 backdrop-blur-md border-b border-gray-800 flex justify-between items-center px-6 py-3 z-50">
            <h1 className="text-sm md:text-base font-light tracking-wider text-gray-200">
                Legal Document Assistant <span className="text-gray-500">- Grounded Chat</span>
            </h1>

            <div className="flex items-center gap-2">
                <motion.div
                    animate={{ opacity: isThinking ? [0.3, 1, 0.3] : 1 }}
                    transition={{ duration: 1.5, repeat: isThinking ? Infinity : 0 }}
                    className={`w-2.5 h-2.5 rounded-full ${isThinking ? 'bg-green-400 shadow-[0_0_10px_#22c55e]' : 'bg-gray-600'}`}
                />
                <span className="text-xs text-gray-400">
                    {isThinking ? 'Reviewing...' : 'Idle'}
                </span>
            </div>
        </nav>
    );
}
