import { useState, useCallback } from 'react';
import { apiClient } from '@/lib/api';
import { ChatResponse, ChatHistoryEntry } from '@/lib/types';

export function useChat(projectId: string, sessionId: string) {
  const [messages, setMessages] = useState<ChatHistoryEntry[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      setIsLoading(true);
      const history = await apiClient.getHistory(projectId, sessionId);
      setMessages(history);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to load history');
    } finally {
      setIsLoading(false);
    }
  }, [projectId, sessionId]);

  const sendMessage = async (query: string) => {
    if (!query.trim()) return;

    // Optimistic user message
    const tempUserMsg: ChatHistoryEntry = {
      id: crypto.randomUUID(),
      project_id: projectId,
      session_id: sessionId,
      role: 'user',
      content: query,
      sources: [],
      retrieval_ms: null,
      created_at: new Date().toISOString()
    };
    
    setMessages(prev => [...prev, tempUserMsg]);
    setIsLoading(true);
    
    try {
      const response = await apiClient.sendMessage(projectId, sessionId, query);
      
      const assistantMsg: ChatHistoryEntry = {
         id: crypto.randomUUID(),
         project_id: projectId,
         session_id: sessionId,
         role: 'assistant',
         content: response.answer,
         sources: response.sources,
         retrieval_ms: response.timing.total_ms,
         created_at: new Date().toISOString()
       };
       
       setMessages(prev => [...prev, assistantMsg]);
       setError(null);
       return response;
    } catch (err: any) {
       setError(err.message || 'Failed to generate response');
       // Remove optimistic message on hard failure
       setMessages(prev => prev.filter(m => m.id !== tempUserMsg.id));
       throw err;
    } finally {
       setIsLoading(false);
    }
  };

  const clearHistory = async () => {
    try {
      await apiClient.clearHistory(projectId, sessionId);
      setMessages([]);
    } catch (err: any) {
      throw Error('Failed to clear history');
    }
  }

  return {
    messages,
    isLoading,
    error,
    loadHistory,
    sendMessage,
    clearHistory
  };
}
