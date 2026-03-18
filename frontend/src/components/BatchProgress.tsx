"use client";

import { useEffect } from 'react';
import { BatchStatus } from '@/lib/types';
import { Loader2, CheckCircle2, XCircle } from 'lucide-react';

interface Props {
  batch: BatchStatus;
  onPoll: (id: string) => Promise<any>;
}

export default function BatchProgress({ batch, onPoll }: Props) {
  const isDone = batch.in_progress === 0 && batch.total > 0;
  
  useEffect(() => {
    if (!isDone) {
      const timer = setInterval(() => {
        onPoll(batch.batch_id);
      }, 3000);
      return () => clearInterval(timer);
    }
  }, [batch.batch_id, isDone, onPoll]);

  const percentage = batch.total > 0 
    ? Math.round(((batch.completed + batch.failed) / batch.total) * 100) 
    : 0;

  return (
    <div className="bg-card border border-border p-4 rounded-xl shadow-sm space-y-3">
      <div className="flex justify-between items-center">
        <div className="flex items-center gap-2">
          {isDone ? (
            <CheckCircle2 className="text-green-500 h-5 w-5" />
          ) : (
            <Loader2 className="animate-spin text-primary h-5 w-5" />
          )}
          <span className="font-medium text-sm">
            Batch Ingestion {isDone ? 'Complete' : 'in Progress'}
          </span>
        </div>
        <span className="text-xs font-mono text-muted-foreground">
          {batch.batch_id.slice(0, 8)}
        </span>
      </div>
      
      <div className="w-full bg-secondary rounded-full h-2 overflow-hidden">
        <div 
          className="bg-primary h-full transition-all duration-500 ease-out" 
          style={{ width: `${percentage}%` }}
        />
      </div>
      
      <div className="flex justify-between text-xs text-muted-foreground">
        <span>{percentage}% - {batch.completed + batch.failed} of {batch.total} done</span>
        {batch.failed > 0 && (
          <span className="flex items-center gap-1 text-destructive">
            <XCircle size={12} /> {batch.failed} failed
          </span>
        )}
      </div>
    </div>
  );
}
