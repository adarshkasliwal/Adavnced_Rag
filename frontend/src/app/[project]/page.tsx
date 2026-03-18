import ChatWindow from '@/components/ChatWindow';
import { ArrowLeft, Upload } from 'lucide-react';
import Link from 'next/link';
import { apiClient } from '@/lib/api';

// Next.js server component to fetch project name for title
export default async function ProjectChatPage({ params }: { params: { project: string } }) {
  let projectName = "Project";
  try {
    const proj = await apiClient.getProject(params.project);
    projectName = proj.name;
  } catch (e) {
    // Fallback if not built with server-side proxy config
  }

  // Generate a random stable session ID per page load for simplicity
  // In a real app, this would be persisted in local storage or URL params
  const sessionId = "session-" + Math.random().toString(36).substring(7);

  return (
    <div className="flex flex-col h-[calc(100vh-3.5rem)] w-full max-w-7xl mx-auto px-2 sm:px-4 py-4 sm:py-6">
      <div className="flex items-center justify-between mb-4 sm:mb-6">
        <div className="flex items-center gap-3">
          <Link href="/" className="p-2 -ml-2 rounded-full hover:bg-secondary text-muted-foreground hover:text-foreground transition-colors">
            <ArrowLeft size={20} />
          </Link>
          <h1 className="text-xl sm:text-2xl font-bold truncate max-w-xs">{projectName}</h1>
        </div>
        
        <Link 
          href={`/${params.project}/upload`}
          className="flex items-center gap-2 bg-secondary text-secondary-foreground border border-border px-3 py-1.5 sm:px-4 sm:py-2 text-sm rounded-md hover:bg-secondary/80 transition-colors shadow-sm"
        >
          <Upload size={16} />
          <span className="hidden sm:inline">Manage Documents</span>
        </Link>
      </div>

      <div className="flex-1 min-h-0 relative">
        <ChatWindow projectId={params.project} sessionId={sessionId} />
      </div>
    </div>
  );
}
