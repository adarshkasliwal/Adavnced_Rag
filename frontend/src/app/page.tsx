import ProjectSelector from "@/components/ProjectSelector";

export default function Home() {
  return (
    <div className="container mx-auto px-4 py-8 max-w-5xl">
      <div className="flex flex-col gap-6 w-full">
        <div>
          <h1 className="text-3xl font-bold tracking-tight mb-2">Projects</h1>
          <p className="text-muted-foreground text-lg">
            Select an existing knowledge base project or create a new one to begin chatting.
          </p>
        </div>
        
        <ProjectSelector />
      </div>
    </div>
  );
}
