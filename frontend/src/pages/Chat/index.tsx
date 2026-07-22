import { useState, useRef, useEffect } from 'react';
import { Button } from '@/components/ui/Button';
import {
  SendHorizontal,
  Bot,
  User,
  Loader2,
  AlertCircle,
  Globe,
  FileText,
  ExternalLink,
  Compass,
} from 'lucide-react';
import { ScrollArea } from '@/components/ui/ScrollArea';
import { useAppStore } from '@/context/store';
import { chatApi } from '@/api/chat';
import ReactMarkdown from 'react-markdown';
import { useMutation } from '@tanstack/react-query';
import { RoutingDecision } from '@/types';

export const Chat = () => {
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  const {
    messages,
    addMessage,
    sessionId,
    selectedDocumentIds,
    enableWebSearch,
    toggleWebSearch,
  } = useAppStore();

  const chatMutation = useMutation({
    mutationFn: chatApi.sendMessage,
    onSuccess: (data) => {
      addMessage({
        id: Date.now().toString() + 'assistant',
        role: 'assistant',
        content: data.answer,
        timestamp: Date.now(),
        routing_decision: data.routing_decision,
        document_sources: data.document_sources,
        web_sources: data.web_sources,
        retrieval_metadata: data.retrieval_metadata,
      });
    },
    onError: (error: any) => {
      addMessage({
        id: Date.now().toString() + 'error',
        role: 'assistant',
        content: `Error: ${error.response?.data?.detail || 'Failed to fetch response. Please try again.'}`,
        timestamp: Date.now(),
      });
    },
  });

  // Auto-scroll to bottom
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, chatMutation.isPending]);

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || chatMutation.isPending) return;

    const userMessage = input.trim();
    setInput('');

    // Add user message
    addMessage({
      id: Date.now().toString() + 'user',
      role: 'user',
      content: userMessage,
      timestamp: Date.now(),
    });

    // Fire API call
    chatMutation.mutate({
      question: userMessage,
      session_id: sessionId,
      selected_document_ids: selectedDocumentIds,
      enable_web_search: enableWebSearch,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const renderBadge = (decision?: RoutingDecision) => {
    if (!decision) return null;
    switch (decision) {
      case 'DOCUMENT_ONLY':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 mb-2">
            <FileText size={12} />
            Documents Only
          </span>
        );
      case 'HYBRID':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20 mb-2">
            <FileText size={12} /> + <Globe size={12} />
            Hybrid (Documents + Web)
          </span>
        );
      case 'WEB_ONLY':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20 mb-2">
            <Globe size={12} />
            Web Search Only
          </span>
        );
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Selection Status Banner */}
      <div className="bg-secondary/50 border-b border-border py-2 px-4 text-xs font-medium text-muted-foreground flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Compass size={14} className="text-primary" />
          <span>
            {selectedDocumentIds.length > 0
              ? `${selectedDocumentIds.length} Document(s) Active for Filtered Search`
              : 'Searching across All Uploaded Documents'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[11px]">Web Search Fallback:</span>
          <span
            className={`font-semibold ${
              enableWebSearch ? 'text-emerald-500' : 'text-muted-foreground'
            }`}
          >
            {enableWebSearch ? 'Enabled' : 'Disabled'}
          </span>
        </div>
      </div>

      <ScrollArea className="flex-1 p-4" ref={scrollRef}>
        <div className="max-w-3xl mx-auto space-y-6 pb-20">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center space-y-4 pt-20">
              <div className="p-4 bg-muted rounded-full">
                <Bot className="w-12 h-12 text-primary" />
              </div>
              <h2 className="text-xl font-semibold">Agentic RAG Assistant</h2>
              <p className="text-muted-foreground max-w-md text-sm">
                Ask questions about your documents. The agent will intelligently route to selected
                documents or Tavily Web Search when extra context is needed.
              </p>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-4 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0 border border-primary/20">
                    <Bot size={18} className="text-primary" />
                  </div>
                )}

                <div
                  className={`relative max-w-[85%] rounded-2xl px-5 py-3.5 text-sm shadow-sm ${
                    msg.role === 'user'
                      ? 'bg-primary text-primary-foreground rounded-tr-sm'
                      : msg.content.startsWith('Error:')
                      ? 'bg-destructive/10 text-destructive border border-destructive/20 rounded-tl-sm'
                      : 'bg-card border border-border text-card-foreground rounded-tl-sm'
                  }`}
                >
                  {/* Routing Badge */}
                  {msg.role === 'assistant' && renderBadge(msg.routing_decision)}

                  <article className="prose prose-sm dark:prose-invert max-w-none break-words">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </article>

                  {/* Sources Attribution */}
                  {msg.role === 'assistant' && (
                    <div className="mt-4 pt-3 border-t border-border/60 space-y-3">
                      {/* Document Sources */}
                      {msg.document_sources && msg.document_sources.length > 0 && (
                        <div>
                          <p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1.5 flex items-center gap-1">
                            <FileText size={12} /> Document Sources
                          </p>
                          <div className="grid gap-1.5">
                            {msg.document_sources.map((doc, idx) => (
                              <div
                                key={idx}
                                className="bg-secondary/40 p-2 rounded text-xs border border-border/50"
                              >
                                <div className="font-medium text-foreground flex justify-between items-center">
                                  <span>📄 {doc.file_name || 'Document'}</span>
                                  <span className="text-[10px] text-muted-foreground">
                                    Page {doc.page_number || 'N/A'}{' '}
                                    {doc.score !== undefined && `(Score: ${doc.score})`}
                                  </span>
                                </div>
                                <p className="text-muted-foreground mt-1 line-clamp-2 text-[11px]">
                                  {doc.content_preview}
                                </p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Web Sources */}
                      {msg.web_sources && msg.web_sources.length > 0 && (
                        <div>
                          <p className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider mb-1.5 flex items-center gap-1">
                            <Globe size={12} /> Web Sources
                          </p>
                          <div className="grid gap-1.5">
                            {msg.web_sources.map((web, idx) => (
                              <div
                                key={idx}
                                className="bg-purple-500/5 p-2 rounded text-xs border border-purple-500/20"
                              >
                                <a
                                  href={web.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="font-medium text-purple-600 dark:text-purple-400 hover:underline flex items-center gap-1"
                                >
                                  🌐 {web.title} <ExternalLink size={10} />
                                </a>
                                <p className="text-muted-foreground mt-1 line-clamp-2 text-[11px]">
                                  {web.snippet}
                                </p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Retrieval Metrics */}
                      {msg.retrieval_metadata && (
                        <div className="text-[10px] text-muted-foreground pt-1 flex items-center justify-between border-t border-border/30">
                          <span>
                            {msg.retrieval_metadata.retrieved_chunks} Chunks Retrieved (
                            {msg.retrieval_metadata.selected_documents} Filtered Docs)
                          </span>
                          <span>Avg Sim: {msg.retrieval_metadata.average_similarity}</span>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {msg.role === 'user' && (
                  <div className="w-8 h-8 rounded-full bg-secondary flex items-center justify-center shrink-0 border">
                    <User size={18} className="text-secondary-foreground" />
                  </div>
                )}
              </div>
            ))
          )}

          {/* Reasoning & Status Animation */}
          {chatMutation.isPending && (
            <div className="flex gap-4 justify-start">
              <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0 border border-primary/20">
                <Bot size={18} className="text-primary" />
              </div>
              <div className="bg-card border border-border rounded-2xl rounded-tl-sm px-5 py-4 shadow-sm flex flex-col gap-2">
                <div className="flex items-center gap-2 text-xs font-medium text-primary animate-pulse">
                  <Loader2 size={14} className="animate-spin" />
                  <span>
                    Evaluating documents
                    {enableWebSearch ? ' & checking Tavily web search...' : '...'}
                  </span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-1.5 h-1.5 bg-primary/50 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                  <span className="w-1.5 h-1.5 bg-primary/50 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                  <span className="w-1.5 h-1.5 bg-primary/50 rounded-full animate-bounce"></span>
                </div>
              </div>
            </div>
          )}

          {chatMutation.isError && (
            <div className="flex justify-center mt-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  chatMutation.mutate({
                    question: messages[messages.length - 1]?.content || '',
                    session_id: sessionId,
                    selected_document_ids: selectedDocumentIds,
                    enable_web_search: enableWebSearch,
                  })
                }
                className="text-xs"
              >
                <AlertCircle className="w-3 h-3 mr-2" />
                Retry Last Request
              </Button>
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Chat Bar Input with Web Search Toggle Button */}
      <div className="p-4 bg-background border-t border-border mt-auto shrink-0 relative z-20 shadow-[0_-10px_40px_-15px_rgba(0,0,0,0.1)]">
        <div className="max-w-3xl mx-auto">
          <form
            onSubmit={handleSubmit}
            className="relative flex items-center overflow-hidden rounded-xl border border-input bg-background focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2 transition-all shadow-sm pr-20"
          >
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                selectedDocumentIds.length > 0
                  ? `Message Agentic RAG (${selectedDocumentIds.length} docs selected)...`
                  : 'Message Agentic RAG (All docs)...'
              }
              className="min-h-[56px] w-full resize-none bg-transparent px-4 py-4 text-sm focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
              rows={1}
              disabled={chatMutation.isPending}
            />

            <div className="absolute right-2 bottom-2 flex items-center gap-1.5">
              {/* Web Search Toggle Button */}
              <button
                type="button"
                onClick={toggleWebSearch}
                title={
                  enableWebSearch
                    ? 'Web Search Enabled (Click to Disable)'
                    : 'Web Search Disabled (Click to Enable)'
                }
                className={`p-2 rounded-lg transition-colors border ${
                  enableWebSearch
                    ? 'bg-purple-500/10 border-purple-500/30 text-purple-600 dark:text-purple-400'
                    : 'bg-muted text-muted-foreground border-transparent hover:bg-accent'
                }`}
              >
                <Globe size={16} />
              </button>

              {/* Submit Button */}
              <Button
                type="submit"
                size="icon"
                disabled={!input.trim() || chatMutation.isPending}
                className={`h-10 w-10 rounded-lg transition-all ${
                  input.trim()
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted text-muted-foreground'
                }`}
              >
                {chatMutation.isPending ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <SendHorizontal className="w-4 h-4" />
                )}
              </Button>
            </div>
          </form>
          <div className="text-center mt-2 text-[10px] text-muted-foreground flex items-center justify-center gap-3">
            <span>AI can make mistakes. Verify important information.</span>
          </div>
        </div>
      </div>
    </div>
  );
};
