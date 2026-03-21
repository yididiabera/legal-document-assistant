import Chat from "./components/Chat";

export default function Home() {
    return (
        <main className="min-h-screen bg-[#0b0b0b] text-white flex items-center justify-center px-4">
            <div className="w-full max-w-3xl">
                <h1 className="text-2xl font-light text-center mb-6 tracking-wide text-gray-300">
                    Legal Document Assistant
                </h1>
                <Chat />
            </div>
        </main>
    );
}
