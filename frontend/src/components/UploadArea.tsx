"use client";

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { UploadCloud, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function UploadArea() {
  const router = useRouter();
  const [isUploading, setIsUploading] = useState(false);
  const [generationMode, setGenerationMode] = useState('Standard');

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return;

    setIsUploading(true);
    const formData = new FormData();
    acceptedFiles.forEach((file) => {
      formData.append('files', file);
    });
    formData.append('generation_mode', generationMode);

    try {
      const response = await axios.post(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      if (response.data && response.data.project_id) {
        router.push(`/project/${response.data.project_id}`);
      }
    } catch (error) {
      console.error('Upload failed', error);
      alert('Upload failed. Please try again.');
    } finally {
      setIsUploading(false);
    }
  }, [router, generationMode]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/png': ['.png'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'application/pdf': ['.pdf'],
    },
    disabled: isUploading
  });

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-xl p-12 flex flex-col items-center justify-center text-center cursor-pointer transition-colors duration-200 ease-in-out",
          isDragActive ? "border-primary bg-primary/5" : "border-border hover:border-primary/50 hover:bg-muted/50",
          isUploading && "opacity-50 cursor-not-allowed"
        )}
      >
      <input {...getInputProps()} />
      {isUploading ? (
        <>
          <Loader2 className="w-12 h-12 text-primary animate-spin mb-4" />
          <p className="text-lg font-medium text-foreground">Uploading and processing design...</p>
          <p className="text-sm text-muted-foreground mt-2">This may take a minute as our AI analyzes the UI.</p>
        </>
      ) : (
        <>
          <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-4">
            <UploadCloud className="w-8 h-8 text-primary" />
          </div>
          <p className="text-xl font-semibold text-foreground">Drag & drop your design files here</p>
          <p className="text-sm text-muted-foreground mt-2">Supports PNG, JPG, JPEG, PDF. You can upload multiple files.</p>
          <button className="mt-6 px-6 py-2 bg-primary text-primary-foreground rounded-md font-medium hover:bg-primary/90 transition-colors">
            Select Files
          </button>
        </>
      )}
      </div>
      
      {!isUploading && (
        <div className="mt-8 max-w-sm mx-auto">
          <label className="block text-sm font-medium text-foreground mb-2">
            AI Generation Mode
          </label>
          <select 
            value={generationMode}
            onChange={(e) => setGenerationMode(e.target.value)}
            className="w-full bg-card border border-border rounded-lg px-4 py-2 text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50"
          >
            <option value="Quick">Quick Mode (Fastest, 1-2 Calls, MVP Scope)</option>
            <option value="Standard">Standard Mode (Balanced, 3-4 Calls, Good Architecture)</option>
            <option value="Enterprise">Enterprise Mode (Deepest, 5-6 Calls, Full Workspace)</option>
          </select>
          <p className="text-xs text-muted-foreground mt-2">
            Select 'Quick' if you are hitting Gemini rate limits or just want a basic MVP backlog.
          </p>
        </div>
      )}
    </div>
  );
}
