import { usePresentation } from "../../context/Presentation";
import { cn } from "../../lib/cn";
import { DataNatureBadge } from "../data/DataNatureBadge";
import { Icon } from "../ui/Icon";

/** Barre du parcours de présentation : étape, explication, navigation, sortie. */
export function PresentationBar() {
  const { steps, index, go, stop } = usePresentation();
  const step = steps[index];
  if (!step) return null;
  const last = index === steps.length - 1;

  return (
    <div className="pointer-events-none fixed inset-x-0 bottom-0 z-40 flex justify-center p-3 sm:p-5">
      <section
        aria-label="Mode présentation"
        aria-live="polite"
        className="card pointer-events-auto w-full max-w-3xl border-line-strong bg-surface/95 px-4 py-3 shadow-2xl backdrop-blur-md"
      >
        <div className="mb-2 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-focus-wash px-2.5 py-0.5 text-caption font-medium text-focus-strong">
              <Icon name="present" className="size-3.5" /> Présentation
            </span>
            <span className="text-caption text-ink-3 tabular-nums">
              Étape {index + 1} sur {steps.length}
            </span>
            <span className="hidden text-caption text-ink-3 md:inline">· ← → ou Espace · Échap pour quitter</span>
          </div>
          <div className="flex items-center gap-2">
            <DataNatureBadge />
            <button type="button" onClick={stop} className="rounded-control p-1.5 text-ink-2 transition-colors hover:bg-surface-3 hover:text-ink" aria-label="Quitter la présentation (Échap)" title="Quitter (Échap)">
              <Icon name="close" />
            </button>
          </div>
        </div>

        <div key={step.id} className="animate-rise">
          <h2 className="text-lead font-semibold text-ink">{step.title}</h2>
          <p className="mt-0.5 text-small text-ink-2">{step.text}</p>
        </div>

        <div className="mt-3 flex items-center justify-between gap-3">
          <ol className="flex items-center gap-1.5" aria-label="Étapes">
            {steps.map((s, i) => (
              <li key={s.id}>
                <button
                  type="button"
                  onClick={() => go(i)}
                  aria-label={`Étape ${i + 1} : ${s.title}`}
                  aria-current={i === index ? "step" : undefined}
                  className={cn("block h-1.5 rounded-full transition-all duration-300", i === index ? "w-6 bg-focus-strong" : i < index ? "w-3 bg-pulse" : "w-3 bg-line-strong hover:bg-control")}
                />
              </li>
            ))}
          </ol>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => go(index - 1)}
              disabled={index === 0}
              className="inline-flex items-center gap-1.5 rounded-control border border-line-strong px-3 py-1.5 text-small text-ink transition-all hover:bg-surface-2 active:scale-[0.98] disabled:opacity-40"
            >
              <Icon name="back" /> Précédent
            </button>
            <button
              type="button"
              onClick={() => (last ? stop() : go(index + 1))}
              className="inline-flex items-center gap-1.5 rounded-control bg-pulse-700 px-3 py-1.5 text-small font-medium text-on-strong transition-all hover:bg-pulse active:scale-[0.98]"
            >
              {last ? "Terminer" : "Suivant"} <Icon name={last ? "close" : "arrow"} />
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}
