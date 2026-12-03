import type { JSX } from "react";
import type { ChatMessage } from "@/features/chat";

import { ChatSteps } from "./ChatSteps";

export interface ChatMessageListProps {
  messages: ChatMessage[];
  pending?: boolean;
}

const BODY = "text-[15px] leading-7 break-words text-slate-100";

export function ChatMessageList({ messages, pending }: ChatMessageListProps): JSX.Element {
  if (messages.length === 0 && !pending) {
    return (
      <div className="flex h-full flex-col items-center justify-center text-center">
        <p className="text-[15px] font-medium text-slate-200">Задайте вопрос</p>
        <p className="mt-1 text-[13px] text-slate-400">
          Подскажу по процедуре банкротства, условиям и порядку работы.
        </p>
      </div>
    );
  }

  return (
    <ul className="flex flex-col gap-5 [&>li:last-child]:pb-5">
      {messages.map((message) =>
        message.role === "user" ? (
          <li key={message.id} className="flex justify-end">
            <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-accent px-4 py-2.5 text-[15px] leading-7 break-words text-white shadow-sm">
              {message.text}
            </div>
          </li>
        ) : (
          <li key={message.id} className="flex justify-start">
            <div className="min-w-0 max-w-[92%] rounded-2xl rounded-bl-sm border border-slate-700/70 bg-slate-900/90 px-4 py-3 shadow-sm sm:max-w-[85%]">
              <p className={`whitespace-pre-wrap ${BODY}`}>{message.text}</p>
              <ChatSteps steps={message.response?.steps ?? []} />
            </div>
          </li>
        ),
      )}
      {pending === true && (
        <li className="flex justify-start">
          <div className="flex items-center gap-2 py-1 pl-1 text-[13px] text-slate-400">
            <span className="flex gap-1">
              <span className="h-1 w-1 animate-bounce rounded-full bg-accent [animation-delay:-0.3s]" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-accent [animation-delay:-0.15s]" />
              <span className="h-1 w-1 animate-bounce rounded-full bg-accent" />
            </span>
            печатает…
          </div>
        </li>
      )}
    </ul>
  );
}
