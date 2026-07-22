import { apiClient } from './client';
import { DocumentItem } from '@/types';

export const documentsApi = {
  getDocuments: async (): Promise<DocumentItem[]> => {
    const response = await apiClient.get<DocumentItem[]>('/documents');
    return response.data;
  },
  deleteDocument: async (documentId: string): Promise<void> => {
    await apiClient.delete(`/documents/${documentId}`);
  },
};
