"use client";

import Markdown from "markdown-to-jsx";
import type { TriageResponse } from "@/lib/types";
import { ConfidenceBadge } from "./ConfidenceBadge";
import { ClassificationTag } from "./ClassificationTag";
import { CitationList } from "./CitationList";
import { SafetyAlert } from "./SafetyAlert";
import { FindingsList } from "./FindingsList";
import { SystemErrorsList } from "./SystemErrorsList";
import { ToolDetailsList } from "./ToolDetailsList";
import { MetricsPanel } from "@/components/metrics/MetricsPanel";
import { CollapsiblePanel } from "@/components/shared/CollapsiblePanel";
import { FeedbackButtons } from "./FeedbackButtons";

interface TriageResultProps {
  response: TriageResponse;
  messageId?: string;
  currentFeedback?: "up" | "down";
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
}

/** Rich triage response rendering with confidence, citations, and safety. */
export function TriageResult({ response, messageId, currentFeedback, onFeedback }: TriageResultProps) {
  const hasFindings = response.verification_findings.length > 0;
  const hasSystemErrors = (response.system_errors ?? []).length > 0;
  const hasToolDetails = (response.tool_details ?? []).length > 0;

  return (
    <div className="space-y-3">
      {response.blocked && <SafetyAlert message={response.response} />}

      {!response.blocked && (
        <>
          <div className="flex flex-wrap items-center gap-2">
            <ClassificationTag classification={response.classification} />
            <ConfidenceBadge
              confidence={response.confidence}
              assessed={response.confidence_assessed ?? true}
            />
          </div>

          <div className="prose prose-sm max-w-none text-slate-800">
            <Markdown>{response.response}</Markdown>
          </div>
        </>
      )}

      <CitationList citations={response.citations} />

      {hasFindings && <FindingsList findings={response.verification_findings} />}

      {hasSystemErrors && <SystemErrorsList errors={response.system_errors} />}

      {hasToolDetails && (
        <CollapsiblePanel title="Data Sources">
          <ToolDetailsList details={response.tool_details} />
        </CollapsiblePanel>
      )}

      <MetricsPanel response={response} />

      {messageId && onFeedback && (
        <FeedbackButtons
          messageId={messageId}
          currentFeedback={currentFeedback}
          onFeedback={onFeedback}
        />
      )}
    </div>
  );
}
