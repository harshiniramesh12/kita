/** Decorative sound-wave bars. `levels` (0-100) renders a live waveform; otherwise bars animate gently. */
const IDLE_PATTERN = [30, 55, 80, 45, 95, 60, 35, 70, 90, 50, 25, 65, 85, 40, 75, 55, 30, 60];

interface SoundWaveProps {
  levels?: number[];
  bars?: number;
  animated?: boolean;
  className?: string;
  barClassName?: string;
}

export function SoundWave({
  levels,
  bars = IDLE_PATTERN.length,
  animated = true,
  className = "h-10",
  barClassName = "bg-brand-gradient",
}: SoundWaveProps) {
  const heights = levels ?? Array.from({ length: bars }, (_, index) => IDLE_PATTERN[index % IDLE_PATTERN.length]);
  return (
    <div className={`flex items-center gap-[3px] ${className}`} aria-hidden>
      {heights.map((height, index) => (
        <span
          key={index}
          className={`w-1 shrink-0 origin-center rounded-full ${barClassName} ${
            animated && !levels ? "animate-wave-bar" : ""
          }`}
          style={{
            height: `${Math.max(12, Math.min(100, height))}%`,
            animationDelay: animated && !levels ? `${(index % 9) * 0.12}s` : undefined,
          }}
        />
      ))}
    </div>
  );
}

/** Soft blue-purple shapes for page backgrounds. Place inside a `relative overflow-hidden` parent. */
export function GradientShapes() {
  return (
    <div className="pointer-events-none absolute inset-0 -z-10 overflow-hidden" aria-hidden>
      <div className="absolute -left-24 -top-24 h-72 w-72 rounded-full bg-brand-sky/25 blur-3xl" />
      <div className="absolute -right-16 top-24 h-80 w-80 rounded-full bg-grape-soft/30 blur-3xl" />
      <div className="absolute bottom-0 left-1/3 h-56 w-56 rounded-full bg-brand-light/60 blur-3xl" />
    </div>
  );
}
