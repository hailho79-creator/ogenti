'use client';

import Link from 'next/link';
import { 
  ArrowRight, Zap, Store, Shield, Code2, MousePointer2,
  Keyboard, MonitorUp, Terminal, FolderOpen, Globe,
  Cpu, Eye, Layers, Sparkles, Lock, HardDrive, KeyRound,
  ShieldCheck, Fingerprint, ServerCrash
} from 'lucide-react';
import { OgentiLogo } from '@/components/common/OgentiLogo';
import { PricingSection } from '@/components/subscription/PricingSection';
import { useEffect, useState, useRef } from 'react';

/* ─────────────── Animated Counter ─────────────── */
function AnimatedNumber({ target, suffix = '' }: { target: number; suffix?: string }) {
  const [count, setCount] = useState(0);
  const ref = useRef<HTMLSpanElement>(null);
  const hasAnimated = useRef(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !hasAnimated.current) {
          hasAnimated.current = true;
          const duration = 1600;
          const start = performance.now();
          const animate = (now: number) => {
            const elapsed = now - start;
            const progress = Math.min(elapsed / duration, 1);
            const ease = 1 - Math.pow(1 - progress, 3);
            setCount(Math.floor(target * ease));
            if (progress < 1) requestAnimationFrame(animate);
          };
          requestAnimationFrame(animate);
        }
      },
      { threshold: 0.3 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [target]);

  return <span ref={ref}>{count.toLocaleString()}{suffix}</span>;
}

/* ─────────────── Scroll-Fade Section ─────────────── */
function FadeInSection({ children, className = '', delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) setVisible(true);
      },
      { threshold: 0.15 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={ref}
      className={`transition-all duration-700 ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}

/* ═══════════════════════════════════════════════════
   HOME PAGE
   ═══════════════════════════════════════════════════ */
export default function HomePage() {
  return (
    <div className="min-h-full bg-black">
      {/* ─── Ambient Background ─── */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-[-30%] left-[-10%] w-[600px] h-[600px] bg-white/[0.015] rounded-full blur-[120px]" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[500px] h-[500px] bg-white/[0.02] rounded-full blur-[100px]" />
      </div>

      {/* ═══════════ HERO ═══════════ */}
      <section className="relative min-h-[90vh] flex items-center justify-center px-6 overflow-hidden">
        {/* Grid Pattern */}
        <div className="absolute inset-0 opacity-[0.03]"
          style={{
            backgroundImage: `linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)`,
            backgroundSize: '60px 60px',
          }}
        />

        {/* Radial Glow */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[500px] bg-gradient-radial from-white/[0.04] to-transparent rounded-full blur-[60px]" />

        <div className="relative max-w-5xl mx-auto text-center z-10">
          <FadeInSection>
            <div className="flex justify-center mb-10">
              <OgentiLogo size={56} variant="dark" />
            </div>
          </FadeInSection>

          <FadeInSection delay={100}>
            <div className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full border border-white/10 bg-white/[0.03] mb-10">
              <span className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
              <span className="text-[11px] text-white/50 font-medium tracking-wider uppercase">Platform Live</span>
            </div>
          </FadeInSection>

          <FadeInSection delay={200}>
            <h1 className="text-6xl sm:text-7xl md:text-8xl font-bold tracking-[-0.04em] leading-[0.9] mb-8">
              <span className="block bg-gradient-to-b from-white via-white to-white/40 bg-clip-text text-transparent">
                AI Agents
              </span>
              <span className="block text-white/20 mt-2">
                That Control
              </span>
              <span className="block text-white/20">
                Your OS
              </span>
            </h1>
          </FadeInSection>

          <FadeInSection delay={350}>
            <p className="text-lg md:text-xl text-white/40 max-w-2xl mx-auto mb-12 leading-relaxed font-light">
              Discover, purchase, and run AI agents that directly interact with your computer.
              Mouse, keyboard, apps — all orchestrated by the LLM of your choice.
            </p>
          </FadeInSection>

          <FadeInSection delay={500}>
            <div className="flex items-center justify-center gap-4">
              <Link href="/marketplace">
                <button className="group flex items-center gap-3 bg-white text-black font-medium px-7 py-3.5 rounded-xl hover:bg-white/90 transition-all active:scale-[0.98]">
                  <Store size={18} />
                  Browse Marketplace
                  <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
                </button>
              </Link>
              <Link href="/workspace">
                <button className="flex items-center gap-3 border border-white/10 text-white/70 font-medium px-7 py-3.5 rounded-xl hover:bg-white/[0.04] hover:text-white hover:border-white/20 transition-all">
                  <Zap size={18} />
                  Open Workspace
                </button>
              </Link>
            </div>
          </FadeInSection>

          {/* Scroll indicator */}
          <FadeInSection delay={800}>
            <div className="mt-24 flex flex-col items-center gap-2 text-white/20">
              <span className="text-[10px] tracking-[0.2em] uppercase">Scroll</span>
              <div className="w-px h-8 bg-gradient-to-b from-white/20 to-transparent" />
            </div>
          </FadeInSection>
        </div>
      </section>

      {/* ═══════════ STATS BAR ═══════════ */}
      <section className="relative border-y border-white/[0.06] bg-white/[0.01]">
        <div className="max-w-6xl mx-auto px-6 py-16">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 md:gap-0 md:divide-x divide-white/[0.06]">
            {[
              { value: 150, suffix: '+', label: 'AI Agents' },
              { value: 12, suffix: 'K+', label: 'Downloads' },
              { value: 8, suffix: '+', label: 'LLM Providers' },
              { value: 99.9, suffix: '%', label: 'Uptime' },
            ].map((stat) => (
              <div key={stat.label} className="text-center px-8">
                <div className="text-4xl md:text-5xl font-bold tracking-tight text-white mb-2">
                  <AnimatedNumber target={stat.value} suffix={stat.suffix} />
                </div>
                <div className="text-sm text-white/30 font-medium">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════ CAPABILITIES — Bento Grid ═══════════ */}
      <section className="relative py-32 px-6">
        <div className="max-w-6xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-20">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">Capabilities</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 mb-6 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Everything You Need
              </h2>
              <p className="text-white/30 max-w-xl mx-auto text-lg font-light">
                A complete platform for discovering, running, and building OS-controlling AI agents.
              </p>
            </div>
          </FadeInSection>

          {/* ── Bento Grid ── */}
          <div className="grid grid-cols-4 md:grid-cols-12 gap-4 auto-rows-[140px]">

            {/* Card 1 — Vision: large hero */}
            <FadeInSection delay={0} className="col-span-4 md:col-span-7 row-span-2">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-8 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="absolute top-0 right-0 w-48 h-48 bg-white/[0.02] rounded-full blur-[80px] group-hover:bg-white/[0.04] transition-all duration-500" />
                <div className="relative z-10 flex flex-col justify-between h-full">
                  <div>
                    <div className="flex items-center gap-2 mb-5">
                      <span className="w-1.5 h-1.5 bg-emerald-400 rounded-full animate-pulse" />
                      <span className="text-[10px] tracking-[0.2em] uppercase text-white/30 font-medium">Live Vision</span>
                    </div>
                    <h3 className="text-2xl md:text-3xl font-bold text-white/90 tracking-tight leading-tight mb-3">
                      Agents That See<br />
                      <span className="text-white/30">Your Entire Screen</span>
                    </h3>
                    <p className="text-[13px] text-white/25 font-light leading-relaxed max-w-md">
                      Real-time screen capture, OCR analysis, and visual reasoning — agents understand exactly what&apos;s happening on your display.
                    </p>
                  </div>
                  <div className="flex items-center gap-3 mt-4">
                    <Eye size={18} className="text-white/20" />
                    <Cpu size={18} className="text-white/15" />
                    <Sparkles size={18} className="text-white/10" />
                  </div>
                </div>
              </div>
            </FadeInSection>

            {/* Card 2 — Orchestration */}
            <FadeInSection delay={80} className="col-span-2 md:col-span-5 row-span-1">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-6 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="relative z-10 flex items-center justify-between h-full">
                  <div>
                    <p className="text-[11px] text-white/25 font-medium tracking-wide uppercase mb-1">Orchestration</p>
                    <p className="text-3xl font-bold tracking-tight bg-gradient-to-b from-white to-white/40 bg-clip-text text-transparent">
                      Multi-Agent
                    </p>
                  </div>
                  <div className="flex flex-col items-center gap-1">
                    <Layers size={28} className="text-white/20 group-hover:text-white/50 transition-colors" />
                    <span className="text-[10px] text-white/15 font-mono">∞ chains</span>
                  </div>
                </div>
              </div>
            </FadeInSection>

            {/* Card 3 — BYOLLM */}
            <FadeInSection delay={160} className="col-span-2 md:col-span-5 row-span-1">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-6 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="relative z-10 flex items-center justify-between h-full">
                  <div>
                    <p className="text-[11px] text-white/25 font-medium tracking-wide uppercase mb-1">Any Model</p>
                    <p className="text-3xl font-bold tracking-tight bg-gradient-to-b from-white to-white/40 bg-clip-text text-transparent">
                      BYOLLM
                    </p>
                  </div>
                  <div className="flex flex-col items-center gap-1">
                    <Shield size={28} className="text-white/20 group-hover:text-white/50 transition-colors" />
                    <span className="text-[10px] text-white/15 font-mono">Your keys</span>
                  </div>
                </div>
              </div>
            </FadeInSection>

            {/* Card 4 — OS Control */}
            <FadeInSection delay={120} className="col-span-4 md:col-span-5 row-span-2">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-8 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="absolute bottom-0 right-0 w-40 h-40 bg-white/[0.015] rounded-full blur-[60px] group-hover:bg-white/[0.03] transition-all duration-500" />
                <div className="relative z-10 flex flex-col justify-between h-full">
                  <div>
                    <div className="flex items-center gap-2 mb-5">
                      <span className="w-1.5 h-1.5 bg-white/30 rounded-full" />
                      <span className="text-[10px] tracking-[0.2em] uppercase text-white/30 font-medium">Full OS Access</span>
                    </div>
                    <h3 className="text-2xl font-bold text-white/90 tracking-tight mb-3">
                      Every Input.<br />
                      <span className="text-white/30">Every Application.</span>
                    </h3>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      { icon: <MousePointer2 size={14} />, label: 'Mouse' },
                      { icon: <Keyboard size={14} />, label: 'Keys' },
                      { icon: <Terminal size={14} />, label: 'Shell' },
                      { icon: <Globe size={14} />, label: 'Browser' },
                    ].map((item) => (
                      <div key={item.label} className="flex items-center gap-2 py-2 px-3 rounded-lg bg-white/[0.02] border border-white/[0.05]">
                        <span className="text-white/25">{item.icon}</span>
                        <span className="text-[11px] text-white/35 font-medium">{item.label}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </FadeInSection>

            {/* Card 5 — Marketplace */}
            <FadeInSection delay={200} className="col-span-4 md:col-span-7 row-span-1">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-6 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="relative z-10 flex items-center justify-between h-full">
                  <div className="flex items-center gap-5">
                    <div className="w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-white/40 group-hover:text-white/70 group-hover:border-white/[0.15] transition-all">
                      <Store size={20} />
                    </div>
                    <div>
                      <h3 className="text-[15px] font-semibold text-white/85 mb-0.5">Marketplace Ecosystem</h3>
                      <p className="text-[12px] text-white/30 font-light">Discover, purchase & monetize AI agents — all in one hub</p>
                    </div>
                  </div>
                  <ArrowRight size={16} className="text-white/10 group-hover:text-white/30 group-hover:translate-x-0.5 transition-all" />
                </div>
              </div>
            </FadeInSection>

            {/* Card 6 — SDK */}
            <FadeInSection delay={240} className="col-span-4 md:col-span-7 row-span-1">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-6 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="relative z-10 flex items-center justify-between h-full">
                  <div className="flex items-center gap-5">
                    <div className="w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-white/40 group-hover:text-white/70 group-hover:border-white/[0.15] transition-all">
                      <Code2 size={20} />
                    </div>
                    <div>
                      <h3 className="text-[15px] font-semibold text-white/85 mb-0.5">TypeScript SDK</h3>
                      <p className="text-[12px] text-white/30 font-light">Build, test & publish agents with a single typed API</p>
                    </div>
                  </div>
                  <span className="text-[11px] font-mono text-white/20 bg-white/[0.03] px-3 py-1 rounded-full border border-white/[0.06]">npm i @ogenti/sdk</span>
                </div>
              </div>
            </FadeInSection>

            {/* Card 7 — Live Monitoring */}
            <FadeInSection delay={280} className="col-span-4 md:col-span-5 row-span-1">
              <div className="group relative h-full rounded-2xl border border-white/[0.06] bg-white/[0.01] p-6 overflow-hidden hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                <div className="relative z-10 flex items-center justify-between h-full">
                  <div className="flex items-center gap-5">
                    <div className="w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-white/40 group-hover:text-white/70 group-hover:border-white/[0.15] transition-all">
                      <MonitorUp size={20} />
                    </div>
                    <div>
                      <h3 className="text-[15px] font-semibold text-white/85 mb-0.5">Live Monitoring</h3>
                      <p className="text-[12px] text-white/30 font-light">WebSocket-powered real-time screen feed & logs</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                    <span className="text-[10px] text-white/30 font-mono">LIVE</span>
                  </div>
                </div>
              </div>
            </FadeInSection>

          </div>
        </div>
      </section>

      {/* ═══════════ OS CAPABILITIES ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-6xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-20">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">OS Integration</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 mb-6 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Beyond Chat, Into Action
              </h2>
              <p className="text-white/30 max-w-xl mx-auto text-lg font-light">
                ogenti agents don&apos;t just talk — they operate your computer directly.
              </p>
            </div>
          </FadeInSection>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
            {[
              { icon: <MousePointer2 size={20} />, label: 'Mouse Control' },
              { icon: <Keyboard size={20} />, label: 'Keyboard Input' },
              { icon: <MonitorUp size={20} />, label: 'Screen Capture' },
              { icon: <FolderOpen size={20} />, label: 'File System' },
              { icon: <Terminal size={20} />, label: 'Terminal Access' },
              { icon: <Globe size={20} />, label: 'Browser Control' },
              { icon: <Layers size={20} />, label: 'App Management' },
              { icon: <Sparkles size={20} />, label: 'Clipboard R/W' },
            ].map((cap, i) => (
              <FadeInSection key={cap.label} delay={i * 60}>
                <div className="group flex items-center gap-3.5 p-4 rounded-xl border border-white/[0.06] bg-white/[0.01] hover:bg-white/[0.04] hover:border-white/[0.12] transition-all duration-300">
                  <div className="text-white/30 group-hover:text-white/70 transition-colors">
                    {cap.icon}
                  </div>
                  <span className="text-[13px] text-white/50 group-hover:text-white/80 font-medium transition-colors">
                    {cap.label}
                  </span>
                </div>
              </FadeInSection>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════ HOW IT WORKS ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-4xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-20">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">Workflow</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Three Steps. That&apos;s It.
              </h2>
            </div>
          </FadeInSection>

          <div className="space-y-0">
            {[
              {
                num: '01',
                title: 'Configure Your LLM',
                desc: 'Connect your preferred AI model — GPT-4, Claude, Gemini, or any OpenAI-compatible endpoint. Your API keys stay on your machine.',
              },
              {
                num: '02',
                title: 'Choose Your Agents',
                desc: 'Browse the marketplace by category. Get agents for coding, design, research, automation. Free and premium options available.',
              },
              {
                num: '03',
                title: 'Run & Watch',
                desc: 'Describe your task, select agents, and watch them work. Real-time screenshots, live logs, full OS control — orchestrated by AI.',
              },
            ].map((step, i) => (
              <FadeInSection key={step.num} delay={i * 120}>
                <div className="group flex gap-8 items-start py-10 border-b border-white/[0.06] last:border-0 hover:bg-white/[0.01] -mx-6 px-6 rounded-xl transition-all">
                  <div className="flex-shrink-0 w-16 h-16 rounded-2xl border border-white/[0.08] bg-white/[0.02] flex items-center justify-center group-hover:border-white/[0.15] transition-all">
                    <span className="text-lg font-mono font-bold text-white/20 group-hover:text-white/50 transition-colors">{step.num}</span>
                  </div>
                  <div className="pt-1">
                    <h3 className="text-xl font-semibold text-white/85 mb-2">{step.title}</h3>
                    <p className="text-[15px] text-white/30 leading-relaxed font-light max-w-lg">{step.desc}</p>
                  </div>
                </div>
              </FadeInSection>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════ SECURITY & PRIVACY ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-6xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-16">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">Trust</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 mb-6 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Your Data, Your Control
              </h2>
              <p className="text-white/30 max-w-xl mx-auto text-lg font-light">
                ogenti is local-first by design. Your keys, your data, your machine — nothing leaves your device unless you choose.
              </p>
            </div>
          </FadeInSection>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-8">
            {[
              {
                icon: <Lock size={22} />,
                title: 'API Keys Stay Local',
                description: 'Your LLM API keys are encrypted and stored on your machine only. They are never transmitted to our servers.',
              },
              {
                icon: <HardDrive size={22} />,
                title: 'Local-First Storage',
                description: 'All data lives in a local SQLite database. Execution logs, agent configs, and history — everything stays on your device.',
              },
              {
                icon: <KeyRound size={22} />,
                title: 'End-to-End Encryption',
                description: 'Sensitive data is encrypted at rest using AES-256. Session tokens are short-lived with automatic rotation.',
              },
              {
                icon: <ShieldCheck size={22} />,
                title: 'Sandboxed Execution',
                description: 'Agents run in a controlled sandbox. You decide which permissions to grant — mouse, keyboard, filesystem, or network access.',
              },
              {
                icon: <Fingerprint size={22} />,
                title: 'Email-Verified Accounts',
                description: 'Every account is email-verified before activation. No bots, no spam — only real users building with AI.',
              },
              {
                icon: <ServerCrash size={22} />,
                title: 'Zero Cloud Dependency',
                description: 'The entire platform runs as a portable desktop app. No cloud servers required. Works fully offline with local LLMs.',
              },
            ].map((item, i) => (
              <FadeInSection key={item.title} delay={i * 80}>
                <div className="group relative h-full p-7 rounded-2xl border border-white/[0.06] bg-white/[0.01] hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300">
                  <div className="flex items-start gap-5">
                    <div className="flex-shrink-0 w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-white/50 group-hover:text-white/80 group-hover:border-white/[0.15] transition-all">
                      {item.icon}
                    </div>
                    <div>
                      <h3 className="text-[15px] font-semibold text-white/90 mb-2">{item.title}</h3>
                      <p className="text-[13px] text-white/35 leading-relaxed font-light">{item.description}</p>
                    </div>
                  </div>
                </div>
              </FadeInSection>
            ))}
          </div>

          {/* Trust badges */}
          <FadeInSection delay={500}>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-10">
              {[
                { label: 'Encryption', value: 'AES-256' },
                { label: 'Auth', value: 'JWT + Email' },
                { label: 'Data Storage', value: '100% Local' },
                { label: 'Open Source', value: 'MIT License' },
              ].map((badge) => (
                <div key={badge.label} className="py-3 px-4 rounded-lg border border-white/[0.05] bg-white/[0.01] text-center">
                  <div className="text-[10px] text-white/30 font-medium mb-0.5">{badge.label}</div>
                  <div className="text-[13px] text-white/60 font-mono">{badge.value}</div>
                </div>
              ))}
            </div>
          </FadeInSection>
        </div>
      </section>

      {/* ═══════════ LLM PROVIDERS ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-5xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-16">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">Compatibility</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 mb-6 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Your AI. Your Rules.
              </h2>
              <p className="text-white/30 max-w-lg mx-auto text-lg font-light">
                Connect any LLM provider. Agents are the plugin layer — you control the brain.
              </p>
            </div>
          </FadeInSection>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { name: 'OpenAI', models: 'GPT-4, GPT-4 Turbo' },
              { name: 'Anthropic', models: 'Claude 3.5 Sonnet, Opus' },
              { name: 'Google', models: 'Gemini Pro, Ultra' },
              { name: 'Mistral', models: 'Large, Mixtral' },
              { name: 'Meta', models: 'Llama 3, CodeLlama' },
              { name: 'Ollama', models: 'Any local model' },
              { name: 'LM Studio', models: 'Any GGUF model' },
              { name: 'Custom', models: 'OpenAI-compatible API' },
            ].map((provider, i) => (
              <FadeInSection key={provider.name} delay={i * 60}>
                <div className="group p-5 rounded-xl border border-white/[0.06] bg-white/[0.01] hover:bg-white/[0.03] hover:border-white/[0.12] transition-all duration-300 text-center">
                  <div className="text-[15px] font-semibold text-white/70 group-hover:text-white/90 transition-colors mb-1">
                    {provider.name}
                  </div>
                  <div className="text-[11px] text-white/25 font-light">{provider.models}</div>
                </div>
              </FadeInSection>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════ DEVELOPER CTA ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-4xl mx-auto">
          <FadeInSection>
            <div className="relative p-12 md:p-16 rounded-3xl border border-white/[0.08] bg-gradient-to-br from-white/[0.03] to-transparent overflow-hidden">
              {/* Decorative glow */}
              <div className="absolute top-0 right-0 w-64 h-64 bg-white/[0.02] rounded-full blur-[80px]" />
              
              <div className="relative text-center">
                <div className="w-14 h-14 rounded-2xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center text-white/40 mx-auto mb-8">
                  <Code2 size={26} />
                </div>
                <h2 className="text-3xl md:text-4xl font-bold tracking-tight mb-4 text-white/90">
                  Build & Sell Agents
                </h2>
                <p className="text-white/30 max-w-xl mx-auto mb-10 text-lg font-light leading-relaxed">
                  Use the TypeScript SDK to create OS-controlling agents. Publish to the marketplace,
                  set your pricing model, and earn from every sale.
                </p>
                <div className="flex items-center justify-center gap-4">
                  <Link href="/developer">
                    <button className="group flex items-center gap-3 bg-white text-black font-medium px-7 py-3.5 rounded-xl hover:bg-white/90 transition-all active:scale-[0.98]">
                      Developer Portal
                      <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
                    </button>
                  </Link>
                </div>
              </div>
            </div>
          </FadeInSection>
        </div>
      </section>

      {/* ═══════════ CODE PREVIEW ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-4xl mx-auto">
          <FadeInSection>
            <div className="text-center mb-16">
              <span className="text-[11px] tracking-[0.25em] uppercase text-white/30 font-medium">SDK</span>
              <h2 className="text-4xl md:text-5xl font-bold tracking-tight mt-4 bg-gradient-to-b from-white to-white/50 bg-clip-text text-transparent">
                Simple to Build
              </h2>
            </div>
          </FadeInSection>

          <FadeInSection delay={150}>
            <div className="rounded-2xl border border-white/[0.08] bg-white/[0.02] overflow-hidden">
              {/* Code window header */}
              <div className="flex items-center gap-2 px-5 py-3.5 border-b border-white/[0.06]">
                <div className="flex gap-1.5">
                  <div className="w-2.5 h-2.5 rounded-full bg-white/[0.08]" />
                  <div className="w-2.5 h-2.5 rounded-full bg-white/[0.08]" />
                  <div className="w-2.5 h-2.5 rounded-full bg-white/[0.08]" />
                </div>
                <span className="text-[11px] text-white/20 font-mono ml-3">my-agent.ts</span>
              </div>
              {/* Code */}
              <div className="p-6 font-mono text-[13px] leading-[1.8] overflow-x-auto">
                <div><span className="text-white/25">import</span> <span className="text-white/50">{'{ AgentPlugin, AgentContext }'}</span> <span className="text-white/25">from</span> <span className="text-white/40">&apos;@ogenti/sdk&apos;</span><span className="text-white/20">;</span></div>
                <div className="h-5" />
                <div><span className="text-white/25">export default class</span> <span className="text-white/70">MyAgent</span> <span className="text-white/25">extends</span> <span className="text-white/50">AgentPlugin</span> <span className="text-white/20">{'{'}</span></div>
                <div className="pl-6"><span className="text-white/30">manifest</span> <span className="text-white/20">=</span> <span className="text-white/20">{'{'}</span></div>
                <div className="pl-12"><span className="text-white/25">name:</span> <span className="text-white/40">&apos;My Agent&apos;</span><span className="text-white/20">,</span></div>
                <div className="pl-12"><span className="text-white/25">category:</span> <span className="text-white/40">&apos;AUTOMATION&apos;</span><span className="text-white/20">,</span></div>
                <div className="pl-12"><span className="text-white/25">capabilities:</span> <span className="text-white/20">[</span><span className="text-white/40">&apos;MOUSE&apos;</span><span className="text-white/20">,</span> <span className="text-white/40">&apos;KEYBOARD&apos;</span><span className="text-white/20">,</span> <span className="text-white/40">&apos;SCREEN&apos;</span><span className="text-white/20">],</span></div>
                <div className="pl-6"><span className="text-white/20">{'}'}</span><span className="text-white/20">;</span></div>
                <div className="h-5" />
                <div className="pl-6"><span className="text-white/25">async</span> <span className="text-white/60">execute</span><span className="text-white/20">(</span><span className="text-white/40">ctx</span><span className="text-white/20">:</span> <span className="text-white/40">AgentContext</span><span className="text-white/20">)</span> <span className="text-white/20">{'{'}</span></div>
                <div className="pl-12"><span className="text-white/25">const</span> <span className="text-white/50">screen</span> <span className="text-white/20">=</span> <span className="text-white/25">await</span> <span className="text-white/40">ctx</span><span className="text-white/20">.</span><span className="text-white/50">captureScreen</span><span className="text-white/20">();</span></div>
                <div className="pl-12"><span className="text-white/25">await</span> <span className="text-white/40">ctx</span><span className="text-white/20">.</span><span className="text-white/50">moveMouse</span><span className="text-white/20">(</span><span className="text-white/50">100</span><span className="text-white/20">,</span> <span className="text-white/50">200</span><span className="text-white/20">);</span></div>
                <div className="pl-12"><span className="text-white/25">await</span> <span className="text-white/40">ctx</span><span className="text-white/20">.</span><span className="text-white/50">typeText</span><span className="text-white/20">(</span><span className="text-white/40">&apos;Hello from ogenti!&apos;</span><span className="text-white/20">);</span></div>
                <div className="pl-6"><span className="text-white/20">{'}'}</span></div>
                <div><span className="text-white/20">{'}'}</span></div>
              </div>
            </div>
          </FadeInSection>

          <FadeInSection delay={300}>
            <div className="grid grid-cols-3 gap-4 mt-6">
              <div className="p-4 rounded-xl border border-white/[0.06] bg-white/[0.01] text-center">
                <div className="text-[11px] text-white/50 font-mono mb-1">Step 1</div>
                <div className="text-[12px] text-white/25">npx ogenti validate</div>
              </div>
              <div className="p-4 rounded-xl border border-white/[0.06] bg-white/[0.01] text-center">
                <div className="text-[11px] text-white/50 font-mono mb-1">Step 2</div>
                <div className="text-[12px] text-white/25">npx ogenti test</div>
              </div>
              <div className="p-4 rounded-xl border border-white/[0.06] bg-white/[0.01] text-center">
                <div className="text-[11px] text-white/50 font-mono mb-1">Step 3</div>
                <div className="text-[12px] text-white/25">npx ogenti publish</div>
              </div>
            </div>
          </FadeInSection>
        </div>
      </section>

      {/* ═══════════ PRICING ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-5xl mx-auto">
          <PricingSection variant="landing" />
        </div>
      </section>

      {/* ═══════════ FOOTER CTA ═══════════ */}
      <section className="relative py-32 px-6 border-t border-white/[0.06]">
        <div className="max-w-3xl mx-auto text-center">
          <FadeInSection>
            <h2 className="text-4xl md:text-6xl font-bold tracking-[-0.03em] mb-6 bg-gradient-to-b from-white to-white/40 bg-clip-text text-transparent">
              Ready to Automate?
            </h2>
            <p className="text-white/30 text-lg font-light mb-12 max-w-lg mx-auto">
              Start using AI agents that go beyond conversation. Control your OS with intelligence.
            </p>
            <Link href="/marketplace">
              <button className="group inline-flex items-center gap-3 bg-white text-black font-semibold px-8 py-4 rounded-xl hover:bg-white/90 transition-all active:scale-[0.98] text-lg">
                Get Started
                <ArrowRight size={20} className="transition-transform group-hover:translate-x-1" />
              </button>
            </Link>
          </FadeInSection>
        </div>
      </section>

      {/* ═══════════ FOOTER ═══════════ */}
      <footer className="relative border-t border-white/[0.06] py-12 px-6">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-6">
            <OgentiLogo size={24} variant="dark" />
          </div>
          <div className="flex items-center gap-8">
            <Link href="/marketplace" className="text-[13px] text-white/25 hover:text-white/50 transition-colors">Marketplace</Link>
            <Link href="/developer" className="text-[13px] text-white/25 hover:text-white/50 transition-colors">Developers</Link>
            <Link href="/settings" className="text-[13px] text-white/25 hover:text-white/50 transition-colors">Settings</Link>
          </div>
          <div className="text-[12px] text-white/15">
            &copy; 2026 OGENTI, Inc.
          </div>
        </div>
      </footer>
    </div>
  );
}
