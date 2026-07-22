import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { Message } from '@/types';

interface AppState {
  sessionId: string;
  activeDocument: string | null;
  selectedDocumentIds: string[];
  enableWebSearch: boolean;
  messages: Message[];
  isSidebarOpen: boolean;
  
  // Actions
  setSessionId: (id: string) => void;
  setActiveDocument: (docName: string | null) => void;
  setSelectedDocumentIds: (ids: string[]) => void;
  toggleDocumentSelection: (id: string) => void;
  selectAllDocuments: (allIds: string[]) => void;
  deselectAllDocuments: () => void;
  setEnableWebSearch: (enable: boolean) => void;
  toggleWebSearch: () => void;
  addMessage: (message: Message) => void;
  clearMessages: () => void;
  toggleSidebar: () => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      sessionId: 'demo',
      activeDocument: null,
      selectedDocumentIds: [],
      enableWebSearch: true,
      messages: [],
      isSidebarOpen: true,

      setSessionId: (id) => set({ sessionId: id }),
      setActiveDocument: (docName) => set({ activeDocument: docName }),
      setSelectedDocumentIds: (ids) => set({ selectedDocumentIds: ids }),
      toggleDocumentSelection: (id) =>
        set((state) => {
          const exists = state.selectedDocumentIds.includes(id);
          const newIds = exists
            ? state.selectedDocumentIds.filter((docId) => docId !== id)
            : [...state.selectedDocumentIds, id];
          return { selectedDocumentIds: newIds };
        }),
      selectAllDocuments: (allIds) => set({ selectedDocumentIds: allIds }),
      deselectAllDocuments: () => set({ selectedDocumentIds: [] }),
      setEnableWebSearch: (enable) => set({ enableWebSearch: enable }),
      toggleWebSearch: () => set((state) => ({ enableWebSearch: !state.enableWebSearch })),
      addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
      clearMessages: () => set({ messages: [] }),
      toggleSidebar: () => set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
    }),
    {
      name: 'chat-storage',
      partialize: (state) => ({
        sessionId: state.sessionId,
        selectedDocumentIds: state.selectedDocumentIds,
        enableWebSearch: state.enableWebSearch,
      }),
    }
  )
);
