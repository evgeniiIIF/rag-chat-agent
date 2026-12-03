import type { JSX } from "react";

export interface ChatAlertsProps {
  historyError: boolean; // историю не удалось загрузить
  onRetryHistory: () => void; // «Повторить»: повторный GET /session/history
  resetError: boolean; // старую сессию не удалось сбросить на сервере
}

/** Два баннера ошибок: загрузка истории и сброс старой сессии. */
export function ChatAlerts({ historyError, onRetryHistory, resetError }: ChatAlertsProps): JSX.Element {
  return (
    <>
      {historyError && (
        <div
          role="alert"
          className="mb-4 flex items-center justify-between gap-3 rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200"
        >
          <span>Не удалось загрузить историю</span>
          <button
            type="button"
            onClick={onRetryHistory}
            className="shrink-0 rounded-md border border-rose-400/40 px-2.5 py-1 text-xs font-medium text-rose-100 transition hover:bg-rose-500/20"
          >
            Повторить
          </button>
        </div>
      )}
      {resetError && (
        <div
          role="alert"
          className="mb-4 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-sm text-amber-200"
        >
          Новый чат открыт, но старую историю не удалось очистить на сервере. Она удалится по TTL.
        </div>
      )}
    </>
  );
}
