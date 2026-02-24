"use client";

import { ChatPage } from "@/components/chat/ChatPage";
import { ErrorBoundary } from "@/components/shared/ErrorBoundary";

export default function Home() {
  return (
    <ErrorBoundary>
      <ChatPage />
    </ErrorBoundary>
  );
}
