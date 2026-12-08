import Sidebar from "@/components/Sidebar";
import TopBar from "@/components/TopBar";
import { SnapshotProvider } from "@/components/SnapshotProvider";
import CommandPalette from "@/components/CommandPalette";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <SnapshotProvider>
      <div className="aurora" aria-hidden />
      <div className="grain" aria-hidden />
      <div className="flex min-h-screen">
        <Sidebar />
        <div className="flex-1 md:ml-64 flex flex-col min-h-screen min-w-0">
          <TopBar />
          <main className="flex-1 p-4 pb-24 md:p-8">{children}</main>
        </div>
      </div>
      <CommandPalette />
    </SnapshotProvider>
  );
}
