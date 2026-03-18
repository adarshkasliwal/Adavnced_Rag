"use client";

import { useChat } from '@/hooks/useChat';
import MessageBubble from './MessageBubble';
import { useRef, useEffect, useState } from 'react';
import { Send, Loader2, RefreshCcw } from 'lucide-react';

export default function ChatWindow({ projectId, sessionId }: { projectId: string; sessionId: string }) {
  const { messages, isLoading, error, loadHistory, sendMessage, clearHistory } = useChat(projectId, sessionId);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    const query = input.trim();
    setInput('');
    try {
      await sendMessage(query);
    } catch (err) {
      setInput(query); // restore on fail
    }
  };

  return (
    <div className="flex flex-col h-full bg-background rounded-xl border border-border overflow-hidden shadow-sm">
      {/* Header */}
      <div className="flex justify-between items-center p-4 border-b border-border bg-card">
        <h2 className="font-semibold flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
          Chat Session
        </h2>
        <button 
          onClick={() => confirm("Clear chat history?") && clearHistory()}
          className="text-muted-foreground hover:text-foreground p-2 rounded-md hover:bg-secondary transition-colors"
          title="Clear chat"
        >
          <RefreshCcw size={16} />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-muted-foreground space-y-4">
            <div className="p-4 bg-secondary rounded-full">
              <Send size={24} className="opacity-50" />
            </div>
            <p>Send a message to start chatting with your knowledge base.</p>
          </div>
        ) : (
          messages.map((m) => <MessageBubble key={m.id} message={m} />)
        )}
        
        {isLoading && (
          <div className="flex items-center gap-3 text-muted-foreground justify-center p-4">
            <Loader2 size={16} className="animate-spin" />
            <span className="text-sm">Thinking & searching...</span>
          </div>
        )}
        {error && (
          <div className="text-center text-destructive text-sm bg-destructive/10 p-3 rounded-md mx-auto max-w-md">
            {error}
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="p-4 bg-card border-t border-border">
        <form onSubmit={handleSubmit} className="relative max-w-4xl mx-auto flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask a question about your documents..."
            className="flex-1 bg-input border border-border text-foreground rounded-full px-5 py-3 pr-14 focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="absolute right-2 top-1.5 p-2 bg-primary text-primary-foreground rounded-full hover:bg-primary/90 disabled:opacity-50 disabled:hover:bg-primary transition-colors flex items-center justify-center"
          >
            {isLoading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
          </button>
        </form>
      </div>
    </div>
  );
}
