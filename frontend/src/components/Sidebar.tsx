"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  FileText,
  Info,
  LayoutDashboard,
  ShieldCheck,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/evaluations", label: "Evaluations", icon: BarChart3 },
  { href: "/about", label: "About", icon: Info },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-60 shrink-0 border-r border-gray-200 bg-gray-50/70 flex flex-col min-h-screen">
      <div className="px-5 py-5 border-b border-gray-200">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="h-7 w-7 rounded-md border border-gray-300 bg-white flex items-center justify-center">
            <ShieldCheck className="h-4 w-4 text-gray-900" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-gray-900">
              TrustDoc AI
            </div>
            <div className="text-[11px] text-gray-500">Zero Silent Errors</div>
          </div>
        </Link>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1" aria-label="Main navigation">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active =
            href === "/" ? pathname === "/" : pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                active
                  ? "bg-white text-gray-900 border border-gray-200 shadow-2xs"
                  : "text-gray-600 hover:bg-gray-100/80 hover:text-gray-900 border border-transparent"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="px-4 py-4 border-t border-gray-200 text-xs text-gray-500 space-y-1">
        <div className="font-medium text-gray-700">BharatGen Patram 1.5</div>
        <div>Track 3: Zero Silent Errors</div>
      </div>
    </aside>
  );
}
