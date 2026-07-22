import { useState, useCallback } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { UploadCloud, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { uploadApi } from '@/api/upload';
import { useAppStore } from '@/context/store';

export const Upload = () => {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle');
  const [errorMessage, setErrorMessage] = useState('');
  
  const { setActiveDocument } = useAppStore();

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setIsDragging(true);
    } else if (e.type === 'dragleave') {
      setIsDragging(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const validateAndSetFile = (selectedFile: File) => {
    setStatus('idle');
    setErrorMessage('');
    if (selectedFile.type !== 'application/pdf') {
      setStatus('error');
      setErrorMessage('Only PDF files are supported.');
      return;
    }
    if (selectedFile.size > 20 * 1024 * 1024) { // 20MB limit
      setStatus('error');
      setErrorMessage('File size exceeds the 20MB limit.');
      return;
    }
    setFile(selectedFile);
    if (!title) {
      // Set default title based on filename (without .pdf)
      setTitle(selectedFile.name.replace(/\.pdf$/i, ''));
    }
  };

  const handleUpload = async () => {
    if (!file || !title.trim()) return;

    setIsUploading(true);
    setProgress(0);
    setStatus('idle');
    
    try {
      await uploadApi.uploadDocument(file, title, (p) => setProgress(p));
      setStatus('success');
      setActiveDocument(title);
    } catch (error: any) {
      setStatus('error');
      setErrorMessage(error.response?.data?.detail || 'An unexpected error occurred during upload.');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto mt-12 p-4">
      <Card>
        <CardHeader>
          <CardTitle>Upload Document</CardTitle>
          <CardDescription>Upload a PDF document to begin asking questions against it.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            <label className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70">
              Paper Title
            </label>
            <Input 
              placeholder="E.g. Attention is All You Need" 
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              disabled={isUploading}
            />
          </div>

          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors cursor-pointer ${
              isDragging ? 'border-primary bg-primary/5' : 'border-border bg-muted/20 hover:bg-muted/50'
            }`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => document.getElementById('file-upload')?.click()}
          >
            <div className="flex flex-col items-center justify-center space-y-4">
              <div className="p-4 bg-background rounded-full shadow-sm border">
                <UploadCloud className="w-8 h-8 text-muted-foreground" />
              </div>
              <div className="space-y-1">
                <p className="text-sm font-medium">
                  Drag & drop your PDF here or
                </p>
                <span className="text-sm text-primary hover:underline cursor-pointer">
                  browse files
                  <input
                    id="file-upload"
                    type="file"
                    className="hidden"
                    accept="application/pdf"
                    onChange={handleFileChange}
                    disabled={isUploading}
                  />
                </span>
              </div>
              {file && (
                <div className="text-sm text-muted-foreground bg-background px-3 py-1 rounded-full border">
                  Selected: <span className="font-medium text-foreground">{file.name}</span>
                </div>
              )}
            </div>
          </div>

          {isUploading && (
            <div className="space-y-2">
              <div className="flex justify-between text-xs text-muted-foreground">
                <span>Uploading...</span>
                <span>{progress}%</span>
              </div>
              <div className="h-2 w-full bg-secondary rounded-full overflow-hidden">
                <div 
                  className="h-full bg-primary transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}

          {status === 'success' && (
             <div className="flex items-center gap-2 text-sm text-green-600 bg-green-500/10 p-3 rounded-md border border-green-500/20">
               <CheckCircle2 className="w-4 h-4" />
               Document uploaded successfully! You can now start a chat.
             </div>
          )}

          {status === 'error' && (
             <div className="flex items-center gap-2 text-sm text-destructive bg-destructive/10 p-3 rounded-md border border-destructive/20">
               <XCircle className="w-4 h-4 min-w-4" />
               {errorMessage}
             </div>
          )}

          <Button 
            className="w-full" 
            disabled={!file || !title.trim() || isUploading}
            onClick={handleUpload}
          >
            {isUploading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {isUploading ? 'Uploading...' : 'Upload Document'}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};
