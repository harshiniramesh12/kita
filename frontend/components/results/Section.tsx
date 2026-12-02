/** Card section with an icon heading, used across the app pages. */
export function Section({
  icon,
  title,
  description,
  actions,
  children,
  className = "",
  id,
}: {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
  id?: string;
}) {
  return (
    <section id={id} className={`card p-5 sm:p-6 ${className}`}>
      <div className="mb-4 flex flex-wrap items-start gap-3">
        {icon && (
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-grape-mist text-grape-royal">
            {icon}
          </span>
        )}
        <div className="min-w-0 flex-1">
          <h2 className="text-lg font-semibold text-ink">{title}</h2>
          {description && <p className="mt-0.5 text-sm leading-relaxed text-ink-soft">{description}</p>}
        </div>
        {actions}
      </div>
      {children}
    </section>
  );
}

/** Numbered step heading for the workspace. */
export function StepHeading({ step, title, done }: { step: number; title: string; done?: boolean }) {
  return (
    <h2 className="mb-4 flex items-center gap-3 text-lg font-semibold text-ink">
      <span
        className={`flex h-8 w-8 items-center justify-center rounded-full text-sm font-bold ${
          done ? "bg-brand-gradient text-white" : "bg-grape-mist text-grape-royal"
        }`}
      >
        {step}
      </span>
      {title}
    </h2>
  );
}
