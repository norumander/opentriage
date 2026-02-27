"use client";

import Markdown from "markdown-to-jsx";
import type { TriageResponse } from "@/lib/types";
import { parseTriageSections, extractUrgencyLevel } from "@/lib/parseTriageSections";
import type { UrgencyLevel } from "@/lib/parseTriageSections";
import { ConfidenceBadge } from "./ConfidenceBadge";
import { ClassificationTag } from "./ClassificationTag";
import { CitationList } from "./CitationList";
import { SafetyAlert } from "./SafetyAlert";
import { FindingsList } from "./FindingsList";
import { SystemErrorsList } from "./SystemErrorsList";
import { ToolDetailsList } from "./ToolDetailsList";
import { MetricsPanel } from "@/components/metrics/MetricsPanel";
import { FeedbackButtons } from "./FeedbackButtons";

interface TriageResultProps {
  response: TriageResponse;
  messageId?: string;
  currentFeedback?: "up" | "down";
  onFeedback?: (messageId: string, rating: "up" | "down") => void;
}

const URGENCY_STYLES: Record<UrgencyLevel, { bg: string; border: string; text: string }> = {
  emergent: {
    bg: "bg-red-50",
    border: "border-red-400",
    text: "text-red-800",
  },
  urgent: {
    bg: "bg-amber-50",
    border: "border-amber-400",
    text: "text-amber-800",
  },
  "semi-urgent": {
    bg: "bg-blue-50",
    border: "border-blue-400",
    text: "text-blue-800",
  },
  "non-urgent": {
    bg: "bg-green-50",
    border: "border-green-400",
    text: "text-green-800",
  },
};

const SECTION_BORDERS: Record<string, string> = {
  "key-findings": "border-l-blue-400",
  considerations: "border-l-amber-400",
};

/** Rich triage response rendering with urgency banner, section cards, and citations. */
export function TriageResult({ response, messageId, currentFeedback, onFeedback }: TriageResultProps) {
  const hasFindings = response.verification_findings.length > 0;
  const hasSystemErrors = (response.system_errors ?? []).length > 0;
  const hasToolDetails = (response.tool_details ?? []).length > 0;

  const sections = !response.blocked ? parseTriageSections(response.response) : [];
  const urgency = sections.length > 0 ? extractUrgencyLevel(sections) : null;

  // Filter out Data Sources section (replaced by CitationList) and Urgency (shown as banner)
  const contentSections = sections.filter(
    (s) => !s.id.includes("data-sources") && !s.id.includes("urgency"),
  );

  // Extract urgency section content for the banner subtitle
  const urgencySection = sections.find((s) => s.id.includes("urgency"));

  return (
    <div className="space-y-3">
      {response.blocked && <SafetyAlert message={response.response} />}

      {!response.blocked && (
        <>
          {urgency && (
            <div
              data-testid="urgency-banner"
              className={`flex items-center justify-between rounded-lg border-2 px-4 py-3 ${URGENCY_STYLES[urgency].bg} ${URGENCY_STYLES[urgency].border}`}
            >
              <div>
                <span className={`text-sm font-bold uppercase ${URGENCY_STYLES[urgency].text}`}>
                  {urgency}
                </span>
                {urgencySection?.content && (
                  <p className={`mt-1 text-sm ${URGENCY_STYLES[urgency].text}`}>
                    {urgencySection.content.replace(/^[#\s*-]+/, "").split("\n")[0]}
                  </p>
                )}
              </div>
              <ConfidenceBadge
                confidence={response.confidence}
                assessed={response.confidence_assessed ?? true}
              />
            </div>
          )}

          <div className="flex flex-wrap items-center gap-2">
            <ClassificationTag classification={response.classification} />
            {!urgency && (
              <ConfidenceBadge
                confidence={response.confidence}
                assessed={response.confidence_assessed ?? true}
              />
            )}
          </div>

          {contentSections.map((section) => (
            <div
              key={section.id}
              className={`rounded-lg border border-slate-200 px-4 py-3 ${
                SECTION_BORDERS[section.id]
                  ? `border-l-4 ${SECTION_BORDERS[section.id]}`
                  : ""
              }`}
            >
              <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
                {section.title}
              </h4>
              <div className="prose prose-sm max-w-none text-slate-800">
                <Markdown>{section.content}</Markdown>
              </div>
            </div>
          ))}

          <p className="text-xs italic text-slate-500">
            This is decision support only. Clinical judgment should guide all actions.
          </p>
        </>
      )}

      <CitationList citations={response.citations} />

      {hasFindings && <FindingsList findings={response.verification_findings} />}

      {hasSystemErrors && <SystemErrorsList errors={response.system_errors} />}

      {hasToolDetails && (
        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Data Retrieved
          </h4>
          <ToolDetailsList details={response.tool_details} />
        </div>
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
