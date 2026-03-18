import { RetrievalTiming } from '@/lib/types';
import { Clock } from 'lucide-react';

export default function TimingBadge({ timing }: { timing: RetrievalTiming }) {
  if (!timing) return null;

  return (
    <div className="group relative inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-secondary/50 border border-border/50 text-[10px] font-medium text-muted-foreground hover:bg-secondary transition-colors cursor-help">
      <Clock size={12} />
      <span>{timing.total_ms}ms</span>

      {/* Hover tooltip breakdown */}
      <div className="absolute bottom-full left-0 mb-2 w-48 p-3 rounded-lg bg-popover border border-border shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10">
        <div className="text-xs font-semibold text-foreground mb-2 pb-1 border-b border-border/50">
          Retrieval Breakdown
        </div>
        <div className="flex flex-col gap-1.5 text-[11px]">
          <div className="flex justify-between">
            <span className="opacity-80">Query Expansion</span>
            <span className="font-mono">{timing.query_expansion_ms}ms</span>
          </div>
          <div className="flex justify-between text-primary/80">
            <span className="opacity-80">Vector Search</span>
            <span className="font-mono">{timing.vector_search_ms}ms</span>
          </div>
          <div className="flex justify-between text-primary/80">
            <span className="opacity-80">Fulltext Search</span>
            <span className="font-mono">{timing.fulltext_search_ms}ms</span>
          </div>
          <div className="flex justify-between text-accent/80">
            <span className="opacity-80">Reranking</span>
            <span className="font-mono">{timing.reranking_ms}ms</span>
          </div>
          <div className="flex justify-between text-green-500/80 pt-1 mt-1 border-t border-border/30 border-dashed">
            <span className="opacity-80">LLM Generation</span>
            <span className="font-mono">{timing.llm_generation_ms}ms</span>
          </div>
        </div>
      </div>
    </div>
  );
}
