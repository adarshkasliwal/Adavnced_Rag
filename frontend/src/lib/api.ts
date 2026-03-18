import {
  Project,
  Document,
  BatchStatus,
  ChatResponse,
  ChatHistoryEntry,
} from './types';

// Depending on deployment, Next.js proxy route or direct backend API
const API_BASE = '/api';

export const apiClient = {
  // --- Projects ---
  async getProjects(): Promise<Project[]> {
    const res = await fetch(`${API_BASE}/projects`);
    if (!res.ok) throw new Error('Failed to fetch projects');
    return res.json();
  },

  async getProject(id: string): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects/${id}`);
    if (!res.ok) throw new Error('Failed to fetch project');
    return res.json();
  },

  async createProject(name: string, description: string): Promise<Project> {
    const res = await fetch(`${API_BASE}/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description }),
    });
    if (!res.ok) throw new Error('Failed to create project');
    return res.json();
  },

  async deleteProject(id: string): Promise<void> {
    const res = await fetch(`${API_BASE}/projects/${id}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete project');
  },

  // --- Documents & Ingestion ---
  async getDocuments(projectId: string): Promise<Document[]> {
    const res = await fetch(`${API_BASE}/projects/${projectId}/documents`);
    if (!res.ok) throw new Error('Failed to fetch documents');
    return res.json();
  },

  async uploadDocuments(projectId: string, files: File[]): Promise<{ batch_id: string; total_pages: number }> {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));

    const res = await fetch(`${API_BASE}/projects/${projectId}/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const errorData = await res.json().catch(() => ({}));
      throw new Error(errorData?.detail?.error || 'Upload failed');
    }
    return res.json();
  },

  async getBatchStatus(batchId: string): Promise<BatchStatus> {
    const res = await fetch(`${API_BASE}/batches/${batchId}/status`);
    if (!res.ok) throw new Error('Failed to fetch batch status');
    return res.json();
  },

  async deleteDocument(projectId: string, docId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/projects/${projectId}/documents/${docId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete document');
  },

  // --- Chat ---
  async getHistory(projectId: string, sessionId: string): Promise<ChatHistoryEntry[]> {
    const res = await fetch(`${API_BASE}/projects/${projectId}/history?session_id=${sessionId}`);
    if (!res.ok) throw new Error('Failed to fetch chat history');
    return res.json();
  },

  async sendMessage(projectId: string, sessionId: string, query: string): Promise<ChatResponse> {
    const res = await fetch(`${API_BASE}/projects/${projectId}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, session_id: sessionId }),
    });
    if (!res.ok) throw new Error('Failed to send message');
    return res.json();
  },

  async clearHistory(projectId: string, sessionId: string): Promise<void> {
    const res = await fetch(`${API_BASE}/projects/${projectId}/history?session_id=${sessionId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to clear history');
  },
};
