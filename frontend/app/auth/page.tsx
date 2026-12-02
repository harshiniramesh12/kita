"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, ArrowLeft, Loader2, Lock, Mail, MailCheck, User } from "lucide-react";
import { Logo } from "@/components/brand/Logo";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { useAuth } from "@/contexts/AuthContext";
import { useI18n } from "@/lib/i18n";

function IconField({
  id,
  label,
  icon,
  hint,
  ...input
}: React.InputHTMLAttributes<HTMLInputElement> & { id: string; label: string; icon: React.ReactNode; hint?: string }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink">
        {label}
      </label>
      <div className="relative">
        <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-muted">{icon}</span>
        <input id={id} className="field pl-11" {...input} />
      </div>
      {hint && <p className="mt-1 text-xs text-ink-muted">{hint}</p>}
    </div>
  );
}

function AuthContent() {
  const { t } = useI18n();
  const searchParams = useSearchParams();
  const [isLogin, setIsLogin] = useState(searchParams.get("mode") !== "register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const { signIn, signUp } = useAuth();
  const router = useRouter();

  /** Plain-language messages for the common Supabase auth errors. */
  const friendlyError = (err: unknown): string => {
    const message = err instanceof Error ? err.message : String(err);
    const lower = message.toLowerCase();
    if (lower.includes("email not confirmed")) return t.auth.emailNotConfirmed;
    if (lower.includes("invalid login credentials")) return t.auth.invalidLogin;
    if (lower.includes("already registered") || lower.includes("already exists")) return t.auth.alreadyRegistered;
    if (lower.includes("rate limit") || lower.includes("too many")) return t.auth.rateLimited;
    return `${t.auth.failed} ${message}`;
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setSentTo(null);
    setLoading(true);
    try {
      if (isLogin) {
        await signIn(email, password);
        router.push("/workspace");
      } else if (await signUp(email, password, name)) {
        // Supabase requires email confirmation: the user is not logged in yet.
        setSentTo(email);
        setIsLogin(true);
        setPassword("");
      } else {
        router.push("/workspace");
      }
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="relative isolate flex min-h-screen flex-col bg-cover bg-center bg-no-repeat"
      style={{ backgroundImage: "url('/main-wallpaper.jpeg')" }}
    >
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-5 sm:px-6">
        <Logo />
        <LanguageSwitcher />
      </header>

      <main className="flex flex-1 items-center justify-center px-4 pb-12 sm:px-6">
        <div className="w-full max-w-md rounded-3xl border border-line bg-white shadow-card">
          <div className="p-6 sm:p-8">
            <h1 className="text-2xl font-bold text-ink">{isLogin ? t.auth.loginTitle : t.auth.registerTitle}</h1>

            {sentTo && (
              <div role="status" className="mt-5 flex gap-2 rounded-xl border border-success/30 bg-success-soft p-3 text-sm text-success-ink">
                <MailCheck className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
                <p>
                  <span className="block font-semibold">{t.auth.checkEmailTitle}</span>
                  {t.auth.checkEmail(sentTo)}
                </p>
              </div>
            )}

            {error && (
              <div role="alert" className="mt-5 flex gap-2 rounded-xl border border-error/30 bg-error-soft p-3 text-sm text-error-ink">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                <p>{error}</p>
              </div>
            )}

            <form onSubmit={submit} className="mt-6 space-y-4">
              {!isLogin && (
                <IconField
                  id="name"
                  label={t.auth.name}
                  icon={<User className="h-5 w-5" />}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder={t.auth.namePlaceholder}
                  autoComplete="name"
                  required
                />
              )}
              <IconField
                id="email"
                type="email"
                label={t.auth.email}
                icon={<Mail className="h-5 w-5" />}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder={t.auth.emailPlaceholder}
                autoComplete="email"
                required
              />
              <IconField
                id="password"
                type="password"
                label={t.auth.password}
                icon={<Lock className="h-5 w-5" />}
                hint={isLogin ? undefined : t.auth.passwordHint}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="••••••••"
                autoComplete={isLogin ? "current-password" : "new-password"}
                minLength={6}
                required
              />
              <button type="submit" disabled={loading} className="btn-primary w-full">
                {loading && <Loader2 className="h-5 w-5 animate-spin" aria-hidden />}
                {loading ? t.auth.processing : isLogin ? t.auth.submitLogin : t.auth.submitRegister}
              </button>
            </form>

            <p className="mt-6 text-center text-ink-soft">
              {isLogin ? t.auth.noAccount : t.auth.haveAccount}{" "}
              <button
                type="button"
                onClick={() => {
                  setIsLogin((value) => !value);
                  setError(null);
                  setSentTo(null);
                }}
                className="font-semibold text-brand-royal hover:underline"
              >
                {isLogin ? t.auth.toRegister : t.auth.toLogin}
              </button>
            </p>

            <div className="mt-6 flex flex-col items-center gap-2 border-t border-line pt-5 text-sm">
              <Link href="/workspace" className="font-semibold text-grape-royal hover:underline">
                {t.auth.continueAsGuest}
              </Link>
              <Link href="/" className="inline-flex items-center gap-1 text-ink-soft hover:text-brand-navy">
                <ArrowLeft className="h-4 w-4" aria-hidden /> {t.auth.backHome}
              </Link>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense>
      <AuthContent />
    </Suspense>
  );
}
