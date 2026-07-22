import { useState } from 'react';
import { useAppStore } from '@/context/store';
import {
  MessageSquare,
  Plus,
  FileUp,
  Settings,
  History,
  CheckSquare,
  Square,
  Search,
  Trash2,
  FileText,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { Button } from '../ui/Button';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { documentsApi } from '@/api/documents';

export const Sidebar = () => {
  const {
    isSidebarOpen,
    selectedDocumentIds,
    toggleDocumentSelection,
    selectAllDocuments,
    deselectAllDocuments,
  } = useAppStore();

  const [searchQuery, setSearchQuery] = useState('');
  const queryClient = useQueryClient();

  const { data: documents = [], isLoading } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.getDocuments,
  });

  const deleteMutation = useMutation({
    mutationFn: documentsApi.deleteDocument,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
    },
  });

  if (!isSidebarOpen) return null;

  const filteredDocuments = documents.filter(
    (doc) =>
      doc.file_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      doc.paper_title.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const allFilteredIds = filteredDocuments.map((doc) => doc.document_id);
  const isAllSelected =
    allFilteredIds.length > 0 &&
    allFilteredIds.every((id) => selectedDocumentIds.includes(id));

  const handleToggleSelectAll = () => {
    if (isAllSelected) {
      deselectAllDocuments();
    } else {
      selectAllDocuments(allFilteredIds);
    }
  };

  return (
    <aside className="w-72 bg-secondary/30 border-r border-border h-screen flex flex-col transition-all duration-300">
      {/* Primary Action Buttons */}
      <div className="p-4 flex flex-col gap-2 border-b border-border">
        <NavLink to="/chat">
          {({ isActive }) => (
            <Button
              variant={isActive ? 'default' : 'outline'}
              className="w-full justify-start gap-2 shadow-sm"
            >
              <Plus size={16} />
              New Chat
            </Button>
          )}
        </NavLink>
        <NavLink to="/upload">
          {({ isActive }) => (
            <Button
              variant={isActive ? 'default' : 'outline'}
              className="w-full justify-start gap-2 shadow-sm"
            >
              <FileUp size={16} />
              Upload Document
            </Button>
          )}
        </NavLink>
      </div>

      {/* Document Selection Section */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            Documents ({selectedDocumentIds.length} Selected)
          </p>
          {documents.length > 0 && (
            <button
              onClick={handleToggleSelectAll}
              className="text-xs text-primary hover:underline font-medium"
            >
              {isAllSelected ? 'Deselect All' : 'Select All'}
            </button>
          )}
        </div>

        {/* Document Search Input */}
        <div className="relative">
          <Search size={14} className="absolute left-2.5 top-2.5 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search documents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 text-xs bg-background border border-input rounded-md focus:outline-none focus:ring-1 focus:ring-primary"
          />
        </div>

        {/* Document List */}
        <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
          {isLoading ? (
            <div className="text-xs text-muted-foreground text-center py-4">Loading docs...</div>
          ) : filteredDocuments.length === 0 ? (
            <div className="text-xs text-muted-foreground text-center py-4">No documents found.</div>
          ) : (
            filteredDocuments.map((doc) => {
              const isSelected = selectedDocumentIds.includes(doc.document_id);
              return (
                <div
                  key={doc.document_id}
                  className={`flex items-center justify-between p-2 rounded-lg text-xs transition-colors border ${
                    isSelected
                      ? 'bg-primary/10 border-primary/30 text-foreground'
                      : 'bg-card border-border hover:bg-accent/50 text-muted-foreground'
                  }`}
                >
                  <button
                    onClick={() => toggleDocumentSelection(doc.document_id)}
                    className="flex items-center gap-2 flex-1 min-w-0 text-left"
                  >
                    {isSelected ? (
                      <CheckSquare size={14} className="text-primary shrink-0" />
                    ) : (
                      <Square size={14} className="shrink-0" />
                    )}
                    <FileText size={14} className="shrink-0 text-muted-foreground" />
                    <span className="truncate font-medium">{doc.file_name}</span>
                  </button>

                  <button
                    onClick={() => deleteMutation.mutate(doc.document_id)}
                    className="text-muted-foreground hover:text-destructive p-1 rounded transition-colors"
                    title="Delete document"
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              );
            })
          )}
        </div>

        <hr className="border-border my-2" />

        {/* History Links */}
        <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
          Sessions
        </p>
        <div className="flex flex-col gap-1">
          <Button variant="ghost" className="w-full justify-start gap-2 font-normal text-xs text-muted-foreground">
            <MessageSquare size={14} />
            Current Session
          </Button>
        </div>
      </div>

      {/* Footer Navigation */}
      <div className="p-4 border-t border-border mt-auto flex flex-col gap-1">
        <NavLink to="/history">
          {({ isActive }) => (
            <Button variant={isActive ? 'secondary' : 'ghost'} className="w-full justify-start gap-2 text-xs">
              <History size={14} />
              History
            </Button>
          )}
        </NavLink>
        <NavLink to="/settings">
          {({ isActive }) => (
            <Button variant={isActive ? 'secondary' : 'ghost'} className="w-full justify-start gap-2 text-xs">
              <Settings size={14} />
              Settings
            </Button>
          )}
        </NavLink>
      </div>
    </aside>
  );
};
