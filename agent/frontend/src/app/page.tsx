"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { ChatPage } from "@/components/chat/ChatPage";
import { ErrorBoundary } from "@/components/shared/ErrorBoundary";

function ChatPageWithParams() {
  const searchParams = useSearchParams();
  const initialPatientId = searchParams.get("patientId") ?? undefined;
  const embedded = searchParams.get("embedded") === "true";

  return <ChatPage initialPatientId={initialPatientId} embedded={embedded} />;
}

export default function Home() {
  return (
    <ErrorBoundary>
      <Suspense>
        <ChatPageWithParams />
      </Suspense>
    </ErrorBoundary>
  );
}
