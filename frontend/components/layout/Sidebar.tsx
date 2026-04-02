"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Briefcase, Search, Users, ClipboardCheck,
  GraduationCap, Network, CheckSquare,
  TrendingUp, Star, LayoutDashboard, LogOut,
} from "lucide-react";

const NAV_ITEMS = {
  recruiter: [
    { href: "/recruiter", label: "Dashboard", icon: LayoutDashboard },
    { href: "/recruiter/jobs/new", label: "JD Generator", icon: Briefcase },
    { href: "/recruiter/search", label: "Talent Search", icon: Search },
    { href: "/recruiter/profiles", label: "Profile Comparison", icon: Users },
    { href: "/recruiter/review", label: "Human Review", icon: ClipboardCheck },
  ],
  manager: [
    { href: "/manager", label: "Dashboard", icon: LayoutDashboard },
    { href: "/manager/learning", label: "Learning Paths", icon: GraduationCap },
    { href: "/manager/succession", label: "Succession Planning", icon: Network },
    { href: "/manager/approvals", label: "Approvals", icon: CheckSquare },
  ],
  employee: [
    { href: "/employee", label: "Dashboard", icon: LayoutDashboard },
    { href: "/employee/career", label: "Career Development", icon: TrendingUp },
    { href: "/employee/reflection", label: "Self Reflection", icon: Star },
  ],
};

interface SidebarProps {
  persona: "recruiter" | "manager" | "employee";
}

const PERSONA_COLORS = {
  recruiter: "bg-blue-600",
  manager: "bg-purple-600",
  employee: "bg-green-600",
};

const PERSONA_LABELS = {
  recruiter: "Recruiter",
  manager: "Manager",
  employee: "Employee",
};

export function Sidebar({ persona }: SidebarProps) {
  const pathname = usePathname();
  const items = NAV_ITEMS[persona] || [];
  const color = PERSONA_COLORS[persona];

  return (
    <aside className="flex h-screen w-56 flex-col border-r bg-white">
      <div className={`${color} px-4 py-4`}>
        <div className="text-white font-bold text-lg">Talent OS</div>
        <div className="text-white/80 text-xs mt-0.5 capitalize">{PERSONA_LABELS[persona]} Portal</div>
      </div>

      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1">
        {items.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-primary/10 text-primary font-medium"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              <Icon className="h-4 w-4 flex-shrink-0" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="border-t p-2">
        <Link
          href="/"
          className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
        >
          <LogOut className="h-4 w-4" />
          Switch Persona
        </Link>
      </div>
    </aside>
  );
}
