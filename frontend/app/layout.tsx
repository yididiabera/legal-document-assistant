import './globals.css'

export const metadata = {
    title: 'Legal Document Assistant',
    description: 'Grounded legal document Q&A with retrieval, reflection, and citations.',
    keywords: ['legal', 'RAG', 'AI', 'documents', 'retrieval'],
    authors: [{ name: 'Legal Document Assistant Team' }],
}

export const viewport = {
    width: 'device-width',
    initialScale: 1,
}

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="en" suppressHydrationWarning>
            <body className="min-h-screen bg-background antialiased">
                <div className="min-h-screen bg-background">
                    {children}
                </div>
            </body>
        </html>
    )
}






