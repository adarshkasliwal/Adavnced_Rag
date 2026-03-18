"use client";

import { useUpload } from '@/hooks/useUpload';
import { useEffect } from 'react';
import UploadZone from '@/components/UploadZone';
import BatchProgress from '@/components/BatchProgress';
import { ArrowLeft, Trash2, FileText, CalendarDays } from 'lucide-react';
import Link from 'next/link';

export default function DocumentUploadPage({ params }: { params: { project: string } }) {
  const { 
    documents, 
    activeBatches, 
    isUploading, 
    error, 
    loadDocuments, 
    uploadFiles, 
    pollBatchStatus,
    deleteDocument 
  } = useUpload(params.project);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  return (
    <div className="container mx-auto px-4 py-8 max-w-5xl">
      <div className="mb-8">
        <Link href={`/${params.project}`} className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors mb-4">
          <ArrowLeft size={16} /> Back to Chat
        </Link>
        <h1 className="text-3xl font-bold tracking-tight">Knowledge Base</h1>
        <p className="text-muted-foreground text-lg mt-2">
          Upload PDF documents to expand the knowledge available to the AI.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-card border border-border rounded-xl p-1 shadow-sm">
            <UploadZone onUpload={uploadFiles} isUploading={isUploading} />
          </div>

          <div className="space-y-4">
            {Array.from(activeBatches.values()).map(batch => (
              <BatchProgress key={batch.batch_id} batch={batch} onPoll={pollBatchStatus} />
            ))}
          </div>
        </div>

        <div className="lg:col-span-2">
          <div className="bg-card border border-border rounded-xl shadow-sm overflow-hidden flex flex-col h-full max-h-[600px]">
             <div className="p-4 sm:p-5 border-b border-border bg-secondary/30 flex justify-between items-center">
               <h2 className="font-semibold text-lg flex items-center gap-2">
                 <FileText className="text-primary" size={20} />
                 Ingested Documents
               </h2>
               <span className="text-sm bg-background border border-border px-2.5 py-1 rounded-full text-muted-foreground font-medium">
                 {documents.length} Files
               </span>
             </div>
             
             <div className="overflow-y-auto flex-1 p-0">
               {documents.length === 0 ? (
                 <div className="p-12 text-center text-muted-foreground flex flex-col items-center justify-center h-full">
                   <FileText size={48} className="opacity-20 mb-4" />
                   <p>No documents uploaded yet.</p>
                 </div>
               ) : (
                 <ul className="divide-y divide-border">
                   {documents.map(doc => (
                     <li key={doc.id} className="p-4 sm:p-5 hover:bg-accent/5 transition-colors flex items-center justify-between group">
                       <div className="flex items-start gap-4 overflow-hidden pr-4">
                         <div className={`mt-1 h-2.5 w-2.5 rounded-full flex-shrink-0 ${
                           doc.status === 'done' ? 'bg-green-500' : 
                           doc.status === 'failed' ? 'bg-destructive' : 'bg-primary animate-pulse'
                         }`} />
                         <div className="overflow-hidden">
                           <p className="font-medium truncate text-foreground" title={doc.filename}>{doc.filename}</p>
                           <div className="flex flex-wrap items-center gap-3 mt-1.5 text-xs text-muted-foreground">
                             <span className="flex items-center gap-1">
                               <FileText size={12} /> {doc.page_count || '?'} pages
                             </span>
                             <span className="flex items-center gap-1">
                               <CalendarDays size={12} /> {new Date(doc.created_at).toLocaleDateString()}
                             </span>
                             <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                               doc.status === 'done' ? 'bg-green-500/10 text-green-600 dark:text-green-400' : 
                               doc.status === 'failed' ? 'bg-destructive/10 text-destructive' : 'bg-primary/10 text-primary'
                             }`}>
                               {doc.status}
                             </span>
                           </div>
                         </div>
                       </div>
                       
                       <button 
                         onClick={() => {
                           if (confirm("Delete this document and all its chunks?")) {
                             deleteDocument(doc.id);
                           }
                         }}
                         className="p-2 text-muted-foreground hover:bg-destructive hover:text-destructive-foreground rounded-md opacity-0 group-hover:opacity-100 transition-all shadow-sm border border-transparent hover:border-destructive/50 flex-shrink-0"
                         title="Delete Document"
                       >
                         <Trash2 size={16} />
                       </button>
                     </li>
                   ))}
                 </ul>
               )}
             </div>
          </div>
        </div>
      </div>
    </div>
  );
}
