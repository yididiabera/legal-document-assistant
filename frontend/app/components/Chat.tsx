'use client';
import { useEffect, useRef, useState } from 'react';
import { Menu } from 'lucide-react';
import ThoughtProcess from './ThoughtProcess';
import MessageBubble from './MessageBubble';
import Navbar from './Navbar';
import HistoryPanel from './HistoryPanel';
import { createWebSocket } from '../lib/websocket';

interface Message {
    author: 'user' | 'bot';
    content: string;
}

type SocketClient = ReturnType<typeof createWebSocket>;

export default function Chat() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [thinkingSteps, setThinkingSteps] = useState<string[]>([]);
    const [inputValue, setInputValue] = useState('');
    const [isThinking, setIsThinking] = useState(false);
    const [isConnected, setIsConnected] = useState(false);
    const [history, setHistory] = useState<{ question: string; answer: string }[]>([]);
    const [showHistory, setShowHistory] = useState(false);
    const socketRef = useRef<SocketClient | null>(null);
    const finalizedRef = useRef(false);
    const pendingQuestionRef = useRef('');

    useEffect(() => {
        const websocketUrl = process.env.NEXT_PUBLIC_WEBSOCKET_URL || 'ws://localhost:8001/ws';
        const ws = createWebSocket(
            websocketUrl,
            (data) => {
                if (data.type === 'status') {
                    if (finalizedRef.current) return;

                    const msg: string = data?.payload?.message || '';
                    if (/done/i.test(msg) || /failed/i.test(msg)) {
                        finalizedRef.current = true;
                        setIsThinking(false);
                        setThinkingSteps((prev) => (msg ? [...prev, msg] : prev));
                        return;
                    }

                    setIsThinking(true);
                    setThinkingSteps((prev) => [...prev, msg]);
                    return;
                }

                if (data.type === 'final_answer') {
                    const answer = data?.payload?.answer || '';
                    const question = pendingQuestionRef.current;

                    setMessages((prev) => [...prev, { author: 'bot', content: answer }]);
                    setThinkingSteps([]);
                    setIsThinking(false);
                    finalizedRef.current = true;

                    if (question) {
                        setHistory((prev) => [{ question, answer }, ...prev]);
                        pendingQuestionRef.current = '';
                    }
                    return;
                }

                if (data.type === 'error') {
                    const error = data?.payload?.error || 'Unexpected error';
                    setMessages((prev) => [...prev, { author: 'bot', content: `Error: ${error}` }]);
                    setThinkingSteps([]);
                    setIsThinking(false);
                    finalizedRef.current = true;
                }
            },
            (connected) => setIsConnected(connected)
        );

        socketRef.current = ws;
        return () => ws.close();
    }, []);

    const sendMessage = (e: React.FormEvent) => {
        e.preventDefault();
        const question = inputValue.trim();
        if (!question || isThinking) return;

        const sent = socketRef.current?.send({ question }) ?? false;
        if (!sent) return;

        pendingQuestionRef.current = question;
        setMessages((prev) => [...prev, { author: 'user', content: question }]);
        setInputValue('');
        setIsThinking(true);
        setThinkingSteps([]);
        finalizedRef.current = false;
    };

    const loadHistoryItem = (item: { question: string; answer: string }) => {
        setShowHistory(false);
        setMessages([
            { author: 'user', content: item.question },
            { author: 'bot', content: item.answer },
        ]);
    };

    const isInputDisabled = !isConnected || isThinking;

    return (
        <div className="relative min-h-screen bg-[#111] text-white">
            <Navbar isThinking={isThinking} />
            <button
                onClick={() => setShowHistory(true)}
                className="absolute top-4 left-4 bg-gray-800/60 p-2 rounded-full hover:bg-gray-700 transition"
            >
                <Menu size={16} />
            </button>

            <div className="pt-16 px-6 md:px-10">
                {!showHistory && (
                    <div className="hidden md:block fixed left-6 top-24 w-60 glass rounded-xl p-4 border border-white/10 text-gray-200">
                        <div className="text-sm font-medium mb-1">Legal document assistant</div>
                        <p className="text-xs text-gray-400">Ask questions about the loaded legal PDF. I retrieve passages, reflect on relevance, and answer with grounded context.</p>
                    </div>
                )}
                <div className="h-[70vh] overflow-y-auto rounded-2xl p-6 shadow-2xl space-y-4 glass">
                    {messages.map((msg, i) => (
                        <MessageBubble key={i} author={msg.author} content={msg.content} />
                    ))}
                    {isThinking && thinkingSteps.length > 0 && <ThoughtProcess steps={thinkingSteps} />}
                </div>

                <form onSubmit={sendMessage} className="flex gap-2 mt-6">
                    <input
                        value={inputValue}
                        onChange={(e) => setInputValue(e.target.value)}
                        placeholder={isConnected ? 'Ask about the legal document...' : 'Connecting to backend...'}
                        disabled={isInputDisabled}
                        className="flex-1 bg-white/5 border border-white/10 rounded-full px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-white/20 backdrop-blur disabled:cursor-not-allowed disabled:opacity-50"
                    />
                    <button
                        type="submit"
                        disabled={isInputDisabled}
                        className="bg-white text-black rounded-full px-4 py-2 text-sm font-medium hover:bg-gray-200 transition shadow disabled:cursor-not-allowed disabled:bg-gray-400 disabled:text-gray-700"
                    >
                        {isThinking ? 'Thinking...' : 'Send'}
                    </button>
                </form>
            </div>

            <HistoryPanel
                isOpen={showHistory}
                onClose={() => setShowHistory(false)}
                history={history}
                onSelect={loadHistoryItem}
            />
        </div>
    );
}
