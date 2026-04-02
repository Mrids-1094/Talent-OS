import { Header } from "@/components/layout/Header";
import Link from "next/link";
import { GraduationCap, Network, CheckSquare, ArrowRight } from "lucide-react";

const QUICK_ACTIONS = [
  { label: "Create Learning Path", href: "/manager/learning", icon: GraduationCap, desc: "AI-generated personalized learning journeys" },
  { label: "Succession Planning", href: "/manager/succession", icon: Network, desc: "Claude Opus advanced succession analysis" },
  { label: "Pending Approvals", href: "/manager/approvals", icon: CheckSquare, desc: "Review and approve AI recommendations" },
];

export default function ManagerDashboard() {
  return (
    <div className="flex flex-col h-full">
      <Header title="Manager Dashboard" subtitle="Team development and succession planning" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-4xl">
          <div className="mb-8">
            <h2 className="text-xl font-semibold mb-1">Team Overview</h2>
            <p className="text-muted-foreground text-sm">AI-assisted tools for developing your team.</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {QUICK_ACTIONS.map((a) => {
              const Icon = a.icon;
              return (
                <Link
                  key={a.href}
                  href={a.href}
                  className="group flex items-start gap-4 rounded-xl border bg-white p-5 hover:shadow-md transition-all hover:-translate-y-0.5"
                >
                  <div className="rounded-lg bg-purple-50 p-2.5">
                    <Icon className="h-5 w-5 text-purple-600" />
                  </div>
                  <div className="flex-1">
                    <div className="font-medium text-sm mb-1">{a.label}</div>
                    <div className="text-xs text-muted-foreground">{a.desc}</div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-muted-foreground mt-0.5 group-hover:text-primary transition-colors" />
                </Link>
              );
            })}
          </div>
        </div>
      </main>
    </div>
  );
}
