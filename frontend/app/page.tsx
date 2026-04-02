import Link from "next/link";
import { Briefcase, Users, TrendingUp, Cpu } from "lucide-react";

const PERSONAS = [
  {
    id: "recruiter",
    label: "Recruiter",
    description: "Generate JDs, search talent, compare candidates, and manage hiring pipelines with AI.",
    icon: Briefcase,
    href: "/recruiter",
    color: "bg-blue-600",
    hoverColor: "hover:bg-blue-700",
    lightBg: "bg-blue-50",
    textColor: "text-blue-700",
  },
  {
    id: "manager",
    label: "Manager",
    description: "Build learning paths, plan succession, and get AI-assisted team development insights.",
    icon: Users,
    href: "/manager",
    color: "bg-purple-600",
    hoverColor: "hover:bg-purple-700",
    lightBg: "bg-purple-50",
    textColor: "text-purple-700",
  },
  {
    id: "employee",
    label: "Employee",
    description: "Create career development plans and reflect on growth with an AI coach.",
    icon: TrendingUp,
    href: "/employee",
    color: "bg-green-600",
    hoverColor: "hover:bg-green-700",
    lightBg: "bg-green-50",
    textColor: "text-green-700",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex flex-col items-center justify-center p-8">
      <div className="max-w-4xl w-full">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center gap-2 rounded-full bg-primary/10 px-4 py-1.5 text-sm font-medium text-primary mb-4">
            <Cpu className="h-4 w-4" />
            Powered by Multi-Agent AI
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-foreground mb-3">
            Talent OS
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto">
            Your intelligent HCM platform. Choose your persona to get started.
          </p>
        </div>

        {/* Persona cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {PERSONAS.map((p) => {
            const Icon = p.icon;
            return (
              <Link
                key={p.id}
                href={p.href}
                className="group rounded-2xl border bg-white p-6 shadow-sm hover:shadow-md transition-all hover:-translate-y-0.5"
              >
                <div className={`inline-flex rounded-xl ${p.lightBg} p-3 mb-4`}>
                  <Icon className={`h-6 w-6 ${p.textColor}`} />
                </div>
                <h2 className="text-xl font-semibold mb-2">{p.label}</h2>
                <p className="text-sm text-muted-foreground mb-5 leading-relaxed">
                  {p.description}
                </p>
                <div className={`inline-flex items-center rounded-lg ${p.color} ${p.hoverColor} px-4 py-2 text-sm font-medium text-white transition-colors`}>
                  Enter as {p.label}
                </div>
              </Link>
            );
          })}
        </div>

        <p className="text-center text-xs text-muted-foreground mt-8">
          Talent OS — Super Agent linking all Talent agents for an HCM portal
        </p>
      </div>
    </main>
  );
}
