import { Sidebar } from '../sidebar/Sidebar';
import { useAppStore } from '@/context/store';
import { PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { Button } from '../ui/Button';

interface MainLayoutProps {
  children: React.ReactNode;
}

export const MainLayout = ({ children }: MainLayoutProps) => {
  const { isSidebarOpen, toggleSidebar } = useAppStore();

  return (
    <div className="flex h-screen w-full bg-background overflow-hidden font-sans">
      <Sidebar />
      <div className="flex-1 flex flex-col h-full relative">
        <header className="h-14 border-b border-border flex items-center px-4 bg-background/95 backdrop-blur z-10">
          <Button
            variant="ghost"
            size="icon"
            onClick={toggleSidebar}
            className="text-muted-foreground hover:text-foreground"
          >
            {isSidebarOpen ? <PanelLeftClose size={20} /> : <PanelLeftOpen size={20} />}
          </Button>
          <div className="ml-4 font-semibold text-sm">
            Agentic RAG Assistant
          </div>
        </header>
        <main className="flex-1 overflow-auto bg-background/50 relative">
          {children}
        </main>
      </div>
    </div>
  );
};
