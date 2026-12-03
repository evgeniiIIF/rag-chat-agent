import type { JSX } from "react";

interface ChatStepsProps {
  steps: string[];
}

/** Свёрнутый журнал шагов агента: счётчик всегда виден, список — по клику. */
export function ChatSteps({ steps }: ChatStepsProps): JSX.Element | null {
  if (steps.length === 0) return null;

  return (
    <details className="mt-3 border-t border-slate-700/70 pt-2">
      <summary className="cursor-pointer text-xs font-medium text-slate-400 transition-colors hover:text-accent">
        Шаги ({steps.length})
      </summary>
      <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs text-slate-400">
        {steps.map((step, index) => (
          <li key={`${String(index)}-${step}`}>{step}</li>
        ))}
      </ol>
    </details>
  );
}
