# Legal Document Assistant Frontend

A chat interface for the Legal Document Assistant.

## Features

- **Grounded Q&A**: Ask questions about the ingested legal PDF
- **Loading States**: Input field and send button disabled while processing
- **Real-time Updates**: Live thought-process visualization over WebSocket
- **History Panel**: Reopen earlier question and answer pairs
- **Responsive Layout**: Works on desktop and mobile

## Components

### `Chat.tsx`
Main chat component with:
- WebSocket connection to backend
- Message state management
- Loading state handling
- Form submission logic
- Local history state

### `ThoughtProcess.tsx`
Thought process visualization component showing:
- Real-time agent thinking steps
- Smooth transitions and animations

## Environment Variables

Create a `.env.local` file with:
```
NEXT_PUBLIC_WEBSOCKET_URL=ws://localhost:8001/ws
```

## Usage

1. Install dependencies: `npm install`
2. Start development server: `npm run dev`
3. Ensure backend is running on port 8001
4. Open `http://localhost:3000`

## WebSocket Message Format

The frontend expects these message types from the backend:

- `connection`: Connection established
- `status`: Thinking step update
- `final_answer`: Final response
- `error`: Error handling





