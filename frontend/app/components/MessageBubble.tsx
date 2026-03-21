import ReactMarkdown from 'react-markdown';

interface Props {
    author: 'user' | 'bot';
    content: string;
}

export default function MessageBubble({ author, content }: Props) {
    const isUser = author === 'user';
    return (
        <div
            className={`flex ${isUser ? 'justify-end' : 'justify-start'} transition`}
        >
            <div
                className={`px-4 py-2 rounded-2xl max-w-[80%] text-sm ${isUser
                    ? 'bg-white text-black rounded-br-none shadow-sm'
                    : 'glass text-gray-100 rounded-bl-none'
                    }`}
            >
                {isUser ? (
                    content
                ) : (
                    <div className="prose prose-invert prose-sm max-w-none">
                        <ReactMarkdown>{content}</ReactMarkdown>
                    </div>
                )}
            </div>
        </div>
    );
}
