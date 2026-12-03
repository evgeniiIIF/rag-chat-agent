import type { JSX } from "react";

import { ChatAlerts } from "@/components/ChatAlerts";
import { ChatComposer } from "@/components/ChatComposer";
import { ChatHeader } from "@/components/ChatHeader";
import { ChatMessageList } from "@/components/ChatMessageList";
import { useChatPage } from "@/features/chat";

/** Страница чата: собирает шапку, ленту и строку ввода, логика — в useChatPage. */
export function ChatPage(): JSX.Element {
  const {
    messages,
    draft,
    setDraft,
    isPending,
    canSend,
    historyError,
    retryHistory,
    resetError,
    inputRef,
    scrollRef,
    send,
    clearChat,
  } = useChatPage();

  return (
    <div className="app-shell">
      <ChatHeader onNewChat={clearChat} />

      <main className="app-main w-full">
        <div ref={scrollRef} className="app-main__scroll scrollbar-chat w-full px-4 py-5 sm:px-4 sm:py-6">
          <div className="mx-auto flex h-full w-full max-w-4xl flex-col">
            <ChatAlerts
              historyError={historyError}
              onRetryHistory={retryHistory}
              resetError={resetError}
            />
            <ChatMessageList messages={messages} pending={isPending} />
          </div>
        </div>
      </main>

      <ChatComposer
        draft={draft}
        canSend={canSend}
        isPending={isPending}
        inputRef={inputRef}
        onDraftChange={setDraft}
        onSend={send}
      />
    </div>
  );
}
