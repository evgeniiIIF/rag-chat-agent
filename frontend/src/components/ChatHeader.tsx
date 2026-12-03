import type { JSX } from "react";

export interface ChatHeaderProps {
  onNewChat: () => void; // кнопка «Новый чат»: новый session_id + сброс старого
}

export function ChatHeader({ onNewChat }: ChatHeaderProps): JSX.Element {
  return (
    <header className="app-header flex h-16 shrink-0 items-center justify-between border-b border-slate-800 bg-slate-900/80 px-4 backdrop-blur-md sm:h-auto sm:px-6 sm:py-4">
      <div className="flex min-w-0 items-center gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 shadow-md shadow-blue-500/20">
          <span className="text-lg leading-none">✨</span>
        </div>
        <div className="min-w-0">
          <h1 className="truncate text-base font-semibold tracking-tight text-white sm:text-lg">Assistant</h1>
          <p className="hidden text-xs text-slate-400 sm:block">Ответы по вашему документу v2</p>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <button
          type="button"
          onClick={onNewChat}
          className="rounded-md border border-slate-700 bg-slate-800/60 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-slate-600 hover:bg-slate-700/60 hover:text-white"
          title="Начать новый диалог (история на сервере очистится)"
        >
          Новый чат
        </button>
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75"></span>
          <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500"></span>
        </span>
      </div>
    </header>
  );
}
