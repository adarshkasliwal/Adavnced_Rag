import { Source } from '@/lib/types';
import { FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';

export default function CitationCard({ source, index }: { source: Source; index: number }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="mt-2 border border-border bg-card rounded-md overflow-hidden text-sm">
      <button 
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between p-2.5 bg-secondary/30 hover:bg-secondary/50 transition-colors text-left"
      >
        <div className="flex items-center gap-2 overflow-hidden">
          <span className="flex-shrink-0 bg-primary/20 text-primary text-xs font-bold px-1.5 py-0.5 rounded-sm">
            {index}
          </span>
          <FileText size={14} className="flex-shrink-0 text-muted-foreground" />
          <span className="font-medium text-foreground truncate">{source.filename}</span>
          <span className="text-muted-foreground text-xs flex-shrink-0">
            (Page {source.page_number})
          </span>
        </div>
        {expanded ? <ChevronUp size={16} className="text-muted-foreground flex-shrink-0" /> : <ChevronDown size={16} className="text-muted-foreground flex-shrink-0" />}
      </button>
      
      {expanded && (
        <div className="p-3 text-sm text-foreground/80 bg-background whitespace-pre-wrap border-t border-border/50">
          {source.excerpt}
        </div>
      )}
    </div>
  );
}
