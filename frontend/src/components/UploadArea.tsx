"use client";

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { UploadCloud, Loader2, CheckCircle, X } from 'lucide-react';
import { cn } from '@/lib/utils';

export default function UploadArea() {
  const router = useRouter();
  const [isUploading, setIsUploading] = useState(false);
  const [generationMode, setGenerationMode] = useState('Standard');

  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length === 0) return;
    setSelectedFiles(prev => [...prev, ...acceptedFiles]);
  }, []);

  const removeFile = (e: React.MouseEvent, indexToRemove: number) => {
    e.stopPropagation();
    setSelectedFiles(prev => prev.filter((_, i) => i !== indexToRemove));
  };

  const handleGenerate = async () => {
    if (selectedFiles.length === 0) return;

    setIsUploading(true);
    const formData = new FormData();
    selectedFiles.forEach((file) => {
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
      setIsUploading(false); // Only set false on error, keep true on success during redirect
    }
  };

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
      ) : selectedFiles.length > 0 ? (
        <>
          <div className="w-16 h-16 rounded-full bg-green-500/10 flex items-center justify-center mb-4">
            <CheckCircle className="w-8 h-8 text-green-500" />
          </div>
          <p className="text-xl font-semibold text-foreground mb-4">{selectedFiles.length} file(s) ready for analysis</p>
          <div className="flex flex-wrap justify-center gap-2 max-w-lg mb-4">
            {selectedFiles.map((f, i) => (
              <div key={i} className="flex items-center bg-secondary text-secondary-foreground px-3 py-1.5 rounded-full text-sm">
                <span className="truncate max-w-[150px]">{f.name}</span>
                <button 
                  onClick={(e) => removeFile(e, i)}
                  className="ml-2 text-muted-foreground hover:text-destructive transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
          <p className="text-sm text-primary hover:underline transition-colors mt-2">
            Click or drag here to add more files
          </p>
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
        <div className="mt-8 max-w-sm mx-auto space-y-6">
          <div>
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

          <button 
            onClick={handleGenerate}
            disabled={selectedFiles.length === 0}
            className={cn(
              "w-full py-4 rounded-xl font-bold text-lg transition-all flex items-center justify-center",
              selectedFiles.length === 0 
                ? "bg-secondary text-muted-foreground cursor-not-allowed"
                : "bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-500 hover:to-purple-500 text-white shadow-xl shadow-purple-500/20 transform hover:-translate-y-1"
            )}
          >
            Generate Enterprise Workspace
          </button>
        </div>
      )}
    </div>
  );
}
