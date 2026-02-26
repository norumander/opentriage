"use client";

interface ConfidenceBadgeProps {
  confidence: number;
  assessed?: boolean;
}

function getConfidenceConfig(confidence: number) {
  if (confidence >= 0.8) {
    return { label: "High", className: "bg-confidence-high-bg text-confidence-high" };
  }
  if (confidence >= 0.6) {
    return { label: "Medium", className: "bg-confidence-medium-bg text-confidence-medium" };
  }
  return { label: "Low", className: "bg-confidence-low-bg text-confidence-low" };
}

/** Color-coded confidence badge (green/amber/red), or grey "Not Assessed". */
export function ConfidenceBadge({ confidence, assessed = true }: ConfidenceBadgeProps) {
  if (!assessed) {
    return (
      <span
        className="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-500"
        aria-label="Confidence: Not Assessed"
      >
        Not Assessed
      </span>
    );
  }

  const config = getConfidenceConfig(confidence);
  const percent = Math.round(confidence * 100);

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${config.className}`}
      aria-label={`Confidence: ${percent}% (${config.label})`}
    >
      {config.label} ({percent}%)
    </span>
  );
}
