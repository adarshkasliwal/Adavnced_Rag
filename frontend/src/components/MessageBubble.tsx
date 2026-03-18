import { ChatHistoryEntry } from '@/lib/types';
import TimingBadge from './TimingBadge';
import CitationCard from './CitationCard';
import ReactMarkdown from 'react-markdown';
import { User, Bot } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function MessageBubble({ message }: { message: ChatHistoryEntry }) {
  const isUser = message.role === 'user';

  return (
    <div className={cn(
      "flex w-full mt-4 space-x-3 max-w-4xl mx-auto",
      isUser ? "justify-end" : "justify-start"
    )}>
      {!isUser && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center border border-primary/20 mt-1">
          <Bot size={18} className="text-primary" />
        </div>
      )}
      
      <div className={cn(
        "flex flex-col gap-2 max-w-[85%]", // Prevent bubble from stretching too far
        isUser ? "items-end" : "items-start"
      )}>
        <div className={cn(
          "px-4 py-3 rounded-2xl shadow-sm overflow-hidden",
          isUser 
            ? "bg-primary text-primary-foreground rounded-tr-sm" 
            : "bg-card border border-border text-foreground rounded-tl-sm"
        )}>
          {isUser ? (
            <div className="whitespace-pre-wrap text-[15px] leading-relaxed">
              {message.content}
            </div>
          ) : (
            <div className="prose prose-sm dark:prose-invert max-w-none text-[15px] leading-relaxed break-words">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Assistant Metadata (Timing & Sources) */}
        {!isUser && (
          <div className="flex flex-col gap-3 w-full pl-1 pr-4">
            {/* Timing Badge Component */}
            {message.retrieval_ms && message.retrieval_ms > 0 && (
               <div className="flex items-center gap-2">
                 <TimingBadge 
                   timing={{
                     total_ms: message.retrieval_ms,
                     query_expansion_ms: 0,
                     vector_search_ms: 0,
                     fulltext_search_ms: 0,
                     reranking_ms: 0,
                     llm_generation_ms: 0
                   }} 
                 />
                 {/* Optionally render cache status if available (not in history model directly, but could be added) */}
               </div>
            )}
            
            {/* Citations */}
            {message.sources && message.sources.length > 0 && (
              <div className="mt-1 space-y-1">
                <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Sources</p>
                {message.sources.map((source, i) => (
                  <CitationCard key={i} source={source} index={i + 1} />
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {isUser && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-secondary flex items-center justify-center border border-border mt-1">
          <User size={18} className="text-muted-foreground" />
        </div>
      )}
    </div>
  );
}
