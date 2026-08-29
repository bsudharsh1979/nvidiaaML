"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { getLearner, setLearner } from "@/lib/api";

const NAV = [
  { href: "/", label: "Home", icon: "◆" },
  { href: "/learn", label: "Learn", icon: "▤" },
  { href: "/tutor", label: "Tutor", icon: "✦" },
  { href: "/concepts", label: "Concept Map", icon: "⬡" },
  { href: "/notebooks", label: "Notebooks", icon: "❏" },
  { href: "/twins", label: "Digital Twins", icon: "◉" },
  { href: "/risks", label: "Risks", icon: "⚠" },
  { href: "/experiments", label: "Experiments", icon: "⚗" },
  { href: "/practice", label: "Practice", icon: "✎" },
  { href: "/review", label: "Review", icon: "↻" },
  { href: "/assessment", label: "Assessment", icon: "★" },
  { href: "/progress", label: "Progress", icon: "▮" },
  { href: "/sources", label: "Sources", icon: "◫" },
];

export function Nav() {
  const pathname = usePathname();
  const [dark, setDark] = useState(true);
  const [learner, setLearnerState] = useState("demo");

  useEffect(() => {
    const stored = window.localStorage.getItem("ata-theme");
    const isDark = stored ? stored === "dark" : true;
    setDark(isDark);
    document.documentElement.classList.toggle("dark", isDark);
    setLearnerState(getLearner());
  }, []);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    window.localStorage.setItem("ata-theme", next ? "dark" : "light");
  };

  return (
    <aside className="flex h-screen w-60 shrink-0 flex-col border-r border-surface-border bg-surface-soft">
      <div className="p-4">
        <Link href="/" className="block">
          <div className="text-sm font-bold leading-tight">Adversarial Twin</div>
          <div className="text-sm font-bold leading-tight text-brand">Academy</div>
        </Link>
        <div className="mt-1 text-[10px] uppercase tracking-wide text-ink-soft">AI security · digital twins</div>
      </div>
      <nav className="flex-1 space-y-0.5 overflow-y-auto px-2">
        {NAV.map((n) => {
          const active = n.href === "/" ? pathname === "/" : pathname.startsWith(n.href);
          return (
            <Link
              key={n.href}
              href={n.href}
              className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm transition ${
                active ? "bg-brand text-white" : "hover:bg-surface"
              }`}
            >
              <span className="w-4 text-center opacity-80">{n.icon}</span>
              {n.label}
            </Link>
          );
        })}
      </nav>
      <div className="space-y-2 border-t border-surface-border p-3 text-xs">
        <div className="flex items-center gap-2">
          <span className="label">Learner</span>
          <input
            className="input py-1 text-xs"
            value={learner}
            onChange={(e) => setLearnerState(e.target.value)}
            onBlur={() => setLearner(learner || "demo")}
          />
        </div>
        <div className="flex items-center justify-between">
          <Link href="/settings" className="hover:text-brand">
            Providers &amp; settings
          </Link>
          <button className="btn py-1" onClick={toggleTheme}>
            {dark ? "☀ Light" : "☾ Dark"}
          </button>
        </div>
      </div>
    </aside>
  );
}
