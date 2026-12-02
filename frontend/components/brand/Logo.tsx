import Link from "next/link";
import { AudioLines } from "lucide-react";

interface LogoProps {
  href?: string;
  onClick?: () => void;
  inverted?: boolean;
}

export function Logo({ href = "/", onClick, inverted = false }: LogoProps) {
  return (
    <Link href={href} onClick={onClick} className="inline-flex items-center gap-2.5 rounded-lg">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-gradient text-white shadow-glow">
        <AudioLines className="h-5 w-5" aria-hidden />
      </span>
      <span className={`text-lg font-bold tracking-tight ${inverted ? "text-white" : "text-brand-navy"}`}>
        Bicara<span className={inverted ? "text-grape-lavender" : "text-grape-royal"}>Kita</span>
      </span>
    </Link>
  );
}
