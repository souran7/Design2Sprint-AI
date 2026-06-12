import UploadArea from '@/components/UploadArea';
import { ArrowRight, Sparkles, Layers, Zap } from 'lucide-react';

export default function Home() {
  return (
    <div className="container max-w-screen-xl mx-auto py-16 px-4">
      <div className="text-center max-w-3xl mx-auto mb-16">
        <h1 className="text-5xl font-extrabold tracking-tight mb-6 bg-gradient-to-r from-blue-400 via-purple-500 to-pink-500 bg-clip-text text-transparent">
          From Design to Agile Sprint in Seconds
        </h1>
        <p className="text-xl text-muted-foreground mb-8">
          Upload your UI designs from Figma or Lovable. Our AI analyzes the components and automatically generates ready-to-use Epics, User Stories, and Technical Tasks.
        </p>
      </div>

      <div className="max-w-4xl mx-auto mb-24">
        <UploadArea />
      </div>

      <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
        <div className="bg-card border border-border p-6 rounded-xl flex flex-col items-center text-center hover:border-primary/50 transition-colors">
          <div className="w-12 h-12 bg-blue-500/10 rounded-full flex items-center justify-center mb-4">
            <Sparkles className="text-blue-500 w-6 h-6" />
          </div>
          <h3 className="text-xl font-semibold mb-2">AI Vision Analysis</h3>
          <p className="text-muted-foreground">Advanced computer vision and OCR detect UI components, buttons, and layouts instantly.</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-xl flex flex-col items-center text-center hover:border-primary/50 transition-colors">
          <div className="w-12 h-12 bg-purple-500/10 rounded-full flex items-center justify-center mb-4">
            <Layers className="text-purple-500 w-6 h-6" />
          </div>
          <h3 className="text-xl font-semibold mb-2">Structured Stories</h3>
          <p className="text-muted-foreground">Generates Gherkin-formatted acceptance criteria, technical subtasks, and edge cases automatically.</p>
        </div>
        <div className="bg-card border border-border p-6 rounded-xl flex flex-col items-center text-center hover:border-primary/50 transition-colors">
          <div className="w-12 h-12 bg-pink-500/10 rounded-full flex items-center justify-center mb-4">
            <Zap className="text-pink-500 w-6 h-6" />
          </div>
          <h3 className="text-xl font-semibold mb-2">Ready to Export</h3>
          <p className="text-muted-foreground">Export directly to Jira, Azure DevOps, Markdown, or JSON to kickstart your sprint.</p>
        </div>
      </div>
    </div>
  );
}
