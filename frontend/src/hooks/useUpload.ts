import { useState, useCallback } from 'react';
import { apiClient } from '@/lib/api';
import { Document, BatchStatus } from '@/lib/types';

export function useUpload(projectId: string) {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [activeBatches, setActiveBatches] = useState<Map<string, BatchStatus>>(new Map());
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDocuments = useCallback(async () => {
    try {
      const docs = await apiClient.getDocuments(projectId);
      setDocuments(docs);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch documents');
    }
  }, [projectId]);

  const uploadFiles = async (files: File[]) => {
    setIsUploading(true);
    setError(null);
    try {
      const { batch_id } = await apiClient.uploadDocuments(projectId, files);
      // Initialize batch tracking
      setActiveBatches(prev => {
        const next = new Map(prev);
        next.set(batch_id, {
          batch_id,
          total: files.length,
          completed: 0,
          failed: 0,
          in_progress: files.length,
          errors: []
        });
        return next;
      });
      // Refresh list to show 'pending' docs immediately
      await loadDocuments();
      return batch_id;
    } catch (err: any) {
      setError(err.message);
      throw err;
    } finally {
      setIsUploading(false);
    }
  };

  const pollBatchStatus = useCallback(async (batchId: string) => {
    try {
      const status = await apiClient.getBatchStatus(batchId);
      setActiveBatches(prev => {
        const next = new Map(prev);
        next.set(batchId, status);
        return next;
      });
      
      // Auto-refresh doc list when status numbers change significantly or it's done
      if (status.in_progress === 0 && status.total > 0) {
        // Complete! One last refresh
        await loadDocuments();
      }
      return status;
    } catch (err: any) {
      console.error('Failed to poll status', err);
      return null;
    }
  }, [loadDocuments]);

  const deleteDocument = async (docId: string) => {
     try {
       await apiClient.deleteDocument(projectId, docId);
       setDocuments(prev => prev.filter(d => d.id !== docId));
     } catch (err: any) {
       setError("Failed to delete document");
     }
  }

  return {
    documents,
    activeBatches,
    isUploading,
    error,
    loadDocuments,
    uploadFiles,
    pollBatchStatus,
    deleteDocument,
    setError
  };
}
