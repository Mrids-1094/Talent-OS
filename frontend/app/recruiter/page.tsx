import { Header } from "@/components/layout/Header";
import Link from "next/link";
import { Briefcase, Search, Users, ClipboardCheck, ArrowRight } from "lucide-react";

const QUICK_ACTIONS = [
  { label: "Generate Job Description", href: "/recruiter/jobs/new", icon: Briefcase, desc: "AI-powered JD creation with quality scoring" },
  { label: "Search Talent", href: "/recruiter/search", icon: Search, desc: "Semantic search with bi-encoder + cross-encoder" },
  { label: "Compare Profiles", href: "/recruiter/profiles", icon: Users, desc: "RAG-based candidate comparison report" },
  { label: "Pending Reviews", href: "/recruiter/review", icon: ClipboardCheck, desc: "Approve or reject AI recommendations" },
];

export default function RecruiterDashboard() {
  return (
    <div className="flex flex-col h-full">
      <Header title="Recruiter Dashboard" subtitle="AI-assisted talent acquisition" />
      <main className="flex-1 overflow-y-auto p-6">
        <div className="max-w-4xl">
          <div className="mb-8">
            <h2 className="text-xl font-semibold mb-1">Welcome back</h2>
            <p className="text-muted-foreground text-sm">
              Use the AI agents below to accelerate your hiring workflow.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {QUICK_ACTIONS.map((a) => {
              const Icon = a.icon;
              return (
                <Link
                  key={a.href}
                  href={a.href}
                  className="group flex items-start gap-4 rounded-xl border bg-white p-5 hover:shadow-md transition-all hover:-translate-y-0.5"
                >
                  <div className="rounded-lg bg-blue-50 p-2.5">
                    <Icon className="h-5 w-5 text-blue-600" />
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
