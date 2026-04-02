import { Sidebar } from "@/components/layout/Sidebar";

export default function EmployeeLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex h-screen bg-slate-50">
      <Sidebar persona="employee" />
      <div className="flex-1 flex flex-col overflow-hidden">{children}</div>
    </div>
  );
}
