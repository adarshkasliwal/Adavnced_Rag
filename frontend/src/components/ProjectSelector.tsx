"use client";

import { useProject } from '@/hooks/useProject';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { formatDistanceToNow } from 'date-fns';
import { Folder, Plus, Trash2, ArrowRight } from 'lucide-react';

export default function ProjectSelector() {
  const { projects, isLoading, error, createProject, deleteProject } = useProject();
  const router = useRouter();
  
  const [isCreating, setIsCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim()) return;
    try {
      const proj = await createProject(newName, newDesc);
      setIsCreating(false);
      setNewName('');
      setNewDesc('');
      router.push(`/${proj.id}`);
    } catch (err) {
      alert("Failed to create project");
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (confirm("Are you sure? This deletes all documents and history.")) {
      await deleteProject(id);
    }
  };

  if (isLoading && projects.length === 0) {
    return <div className="animate-pulse space-y-4">
      <div className="h-24 bg-muted rounded-xl"></div>
      <div className="h-24 bg-muted rounded-xl"></div>
    </div>;
  }

  return (
    <div className="space-y-8">
      {error && <div className="text-destructive bg-destructive/10 p-4 rounded-md">{error}</div>}

      <div className="flex justify-between items-center">
        <h2 className="text-xl font-semibold">Your Knowledge Bases</h2>
        <button 
          onClick={() => setIsCreating(!isCreating)}
          className="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-md hover:bg-primary/90 transition-colors"
        >
          <Plus size={18} />
          <span>New Project</span>
        </button>
      </div>

      {isCreating && (
        <form onSubmit={handleCreate} className="bg-card border border-border p-6 rounded-xl shadow-sm space-y-4 animate-in slide-in-from-top-4">
          <div>
            <label className="block text-sm font-medium mb-1">Project Name</label>
            <input 
              autoFocus
              required
              className="w-full bg-input border-border rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-ring outline-none" 
              placeholder="e.g. HR Policies 2024"
              value={newName}
              onChange={e => setNewName(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Description (Optional)</label>
            <textarea 
              className="w-full bg-input border-border rounded-md px-3 py-2 text-sm max-h-32 focus:ring-2 focus:ring-ring outline-none"
              placeholder="What kind of documents will this contain?"
              value={newDesc}
              onChange={e => setNewDesc(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" onClick={() => setIsCreating(false)} className="px-4 py-2 text-sm hover:bg-muted rounded-md transition-colors">
              Cancel
            </button>
            <button type="submit" className="bg-primary text-primary-foreground px-4 py-2 text-sm rounded-md hover:bg-primary/90 transition-colors">
              Create & Enter
            </button>
          </div>
        </form>
      )}

      {projects.length === 0 && !isCreating ? (
        <div className="text-center py-12 border border-dashed border-border rounded-xl">
          <Folder className="mx-auto h-12 w-12 text-muted-foreground/50 mb-3" />
          <h3 className="text-lg font-medium">No projects yet</h3>
          <p className="text-muted-foreground text-sm mt-1">Create your first RAG project to start uploading documents.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {projects.map(p => (
            <div 
              key={p.id} 
              onClick={() => router.push(`/${p.id}`)}
              className="group cursor-pointer bg-card hover:bg-accent/5 transition-colors border border-border p-5 rounded-xl shadow-sm flex flex-col h-full"
            >
              <div className="flex justify-between items-start mb-2">
                <h3 className="text-lg font-bold flex items-center gap-2">
                  <Folder size={18} className="text-primary" />
                  {p.name}
                </h3>
                <button 
                  onClick={(e) => handleDelete(e, p.id)}
                  className="text-muted-foreground hover:text-destructive opacity-0 group-hover:opacity-100 transition-opacity p-1"
                  title="Delete project"
                >
                  <Trash2 size={16} />
                </button>
              </div>
              <p className="text-sm text-muted-foreground flex-1 line-clamp-2">
                {p.description || "No description provided."}
              </p>
              <div className="flex justify-between items-center mt-4 pt-4 border-t border-border/50">
                <span className="text-xs text-muted-foreground">
                  Updated {formatDistanceToNow(new Date(p.updated_at), { addSuffix: true })}
                </span>
                <span className="text-xs font-medium text-primary flex items-center gap-1 group-hover:translate-x-1 transition-transform">
                  Enter <ArrowRight size={14} />
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
