import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { BookOpen, ClipboardList, Home, Menu, PlusCircle, Settings as SettingsIcon, X } from 'lucide-react';
import { configApi } from '../api/client';
import type { ConfigStatus } from '../types';

const NAV = [
  { to: '/', label: 'Dashboard', icon: Home, end: true },
  { to: '/new', label: 'New Inspection', icon: PlusCircle, end: false },
  { to: '/history', label: 'Inspection History', icon: ClipboardList, end: false },
  { to: '/references', label: 'Reference Documents', icon: BookOpen, end: false },
  { to: '/settings', label: 'Settings', icon: SettingsIcon, end: false },
];

export default function Layout() {
  const [open, setOpen] = useState(false);
  const [cfg, setCfg] = useState<ConfigStatus | null>(null);
  const location = useLocation();
  useEffect(() => { setOpen(false); }, [location.pathname]);
  useEffect(() => {
    configApi.status().then(setCfg).catch(() => setCfg(null));
  }, [location.pathname]);

  const sidebar = (
    <div className="flex h-full flex-col bg-navy text-white">
      <div className="flex items-center gap-3 px-5 py-5">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand text-white">
          <Home className="h-5 w-5" />
        </div>
        <div>
          <p className="text-sm font-bold leading-tight">AI Home Inspection</p>
          <p className="text-xs text-white/60">&amp; Property Assessment</p>
        </div>
      </div>
      <nav className="flex-1 space-y-1 px-3">
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end}
            className={({ isActive }) => `flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-white/10 text-white' : 'text-white/70 hover:bg-white/5 hover:text-white'}`}>
            <Icon className="h-4.5 w-4.5 shrink-0" />{label}
          </NavLink>
        ))}
      </nav>
      <div className="space-y-2 px-4 py-4 text-xs">
        <div className={`rounded-md border px-3 py-2 ${cfg?.gemini_configured ? 'border-emerald-400/30 bg-emerald-400/10 text-emerald-100' : 'border-amber-400/30 bg-amber-400/10 text-amber-100'}`}>
          {cfg === null ? 'Checking AI configuration…' : cfg.gemini_configured
            ? <>Gemini connected<br /><span className="opacity-70">{cfg.gemini_model}</span></>
            : <>Gemini not configured<br /><span className="opacity-80">Add GEMINI_API_KEY to backend/.env</span></>}
        </div>
        <p className="px-1 text-white/40">Photo-based assessment only — not a certified structural inspection.</p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 lg:block">{sidebar}</aside>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 h-full w-72">
            <button className="absolute right-3 top-3 z-10 rounded-md bg-white/10 p-1.5" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
            {sidebar}
          </aside>
        </div>
      )}
      <div className="min-w-0 flex-1">
        <header className="flex items-center gap-3 border-b border-line bg-white px-4 py-3 lg:hidden">
          <button onClick={() => setOpen(true)} className="rounded-md border border-line p-2" aria-label="Open menu"><Menu className="h-5 w-5" /></button>
          <span className="font-semibold">AI Home Inspection</span>
        </header>
        <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6"><Outlet /></main>
      </div>
    </div>
  );
}
