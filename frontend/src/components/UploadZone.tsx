"use client";

import { useCallback, useState } from 'react';
import { useDropzone, FileRejection } from 'react-dropzone';
import { UploadCloud, File, AlertCircle } from 'lucide-react';

interface Props {
  onUpload: (files: File[]) => Promise<any>;
  isUploading: boolean;
}

export default function UploadZone({ onUpload, isUploading }: Props) {
  const [errorMsg, setErrorMsg] = useState('');
  
  const onDrop = useCallback(async (acceptedFiles: File[], fileRejections: FileRejection[]) => {
    setErrorMsg('');
    
    if (fileRejections.length > 0) {
      setErrorMsg(`Rejected ${fileRejections.length} files (must be PDF < 200MB)`);
      return;
    }

    if (acceptedFiles.length === 0) return;

    try {
      await onUpload(acceptedFiles);
    } catch (err: any) {
      setErrorMsg(err.message || 'Upload failed');
    }
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ 
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxSize: 200 * 1024 * 1024, // 200MB
    disabled: isUploading
  });

  return (
    <div className="space-y-4">
      {errorMsg && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive rounded-lg flex items-start gap-3">
          <AlertCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div className="text-sm font-medium">{errorMsg}</div>
        </div>
      )}
      
      <div 
        {...getRootProps()} 
        className={`relative overflow-hidden border-2 border-dashed rounded-xl p-12 transition-all duration-200 ease-in-out cursor-pointer flex flex-col items-center justify-center text-center
          ${isDragActive ? 'border-primary bg-primary/5 scale-[1.02]' : 'border-border bg-card hover:bg-accent/30'}
          ${isUploading ? 'opacity-50 pointer-events-none' : ''}
        `}
      >
        <input {...getInputProps()} />
        
        <div className={`p-4 rounded-full bg-secondary mb-4 transition-transform duration-300 ${isDragActive ? 'scale-110 bg-primary/10 text-primary' : 'text-muted-foreground'}`}>
          <UploadCloud size={32} />
        </div>
        
        <h3 className="text-xl font-bold mb-2">
          {isDragActive ? 'Drop PDFs here' : 'Select or drag PDFs'}
        </h3>
        
        <p className="text-muted-foreground max-w-xs mx-auto mb-6">
          Upload PDF documents to build your knowledge base.
        </p>

        <div className="bg-background border border-border rounded-md px-4 py-2 text-sm font-medium shadow-sm flex items-center gap-2">
          <File size={16} className="text-primary" />
          Browse Files
        </div>
      </div>
    </div>
  );
}
