"use client";

import Link from "next/link";
import { ArrowRight, BookOpen, CheckCircle2, Mic } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { SoundWave } from "@/components/decor/SoundWave";
import { LanguageCards } from "@/components/LanguageSwitcher";
import { useI18n } from "@/lib/i18n";

const STEP_ICONS = [BookOpen, Mic, CheckCircle2];

export default function WelcomePage() {
  const { t } = useI18n();

  return (
    <div
      className="relative isolate flex min-h-screen flex-col bg-cover bg-center bg-no-repeat"
      style={{ backgroundImage: "url('/main-wallpaper.jpeg')" }}
    >
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-5 sm:px-6">
        <Logo />
        <Link href="/auth" className="btn-secondary min-h-10 px-4 text-sm">
          {t.welcome.login}
        </Link>
      </header>

      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col items-center px-4 pb-12 pt-6 text-center sm:px-6 sm:pt-12">
        <span className="flex h-20 w-20 items-center justify-center rounded-3xl bg-brand-gradient text-white shadow-glow">
          <Mic className="h-10 w-10" aria-hidden />
        </span>
        <h1 className="mt-6 text-balance text-3xl font-extrabold leading-tight text-brand-navy sm:text-5xl">
          {t.welcome.title}
        </h1>
        <p className="mt-4 max-w-lg text-lg leading-relaxed text-ink-soft">{t.welcome.subtitle}</p>
        <SoundWave className="mt-6 h-10" bars={24} />

        <ol className="mt-8 grid w-full grid-cols-3 gap-3">
          {t.welcome.steps.map((step, index) => {
            const Icon = STEP_ICONS[index];
            return (
              <li key={step} className="card flex flex-col items-center gap-2 p-4">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-grape-mist text-grape-royal">
                  <Icon className="h-6 w-6" aria-hidden />
                </span>
                <span className="text-sm font-semibold text-ink sm:text-base">{step}</span>
              </li>
            );
          })}
        </ol>

        <div className="mt-8 w-full max-w-md">
          <LanguageCards />
        </div>

        <Link href="/workspace" className="btn-primary mt-6 w-full max-w-md text-base">
          {t.welcome.start} <ArrowRight className="h-5 w-5" aria-hidden />
        </Link>
      </main>

      <footer className="pb-6 text-center text-sm text-ink-muted">{t.welcome.footer}</footer>
    </div>
  );
}
