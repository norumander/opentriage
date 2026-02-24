"use client";

/**
 * Non-dismissable FDA CDS disclaimer banner.
 * Must always be visible per regulatory requirements.
 */
export function Disclaimer() {
  return (
    <div
      role="alert"
      className="border-clinical-primary/20 bg-clinical-primary/5 border-b px-4 py-2 text-center text-sm"
    >
      <strong className="text-clinical-primary font-semibold">
        Clinical Decision Support Only
      </strong>
      <span className="ml-2 text-slate-800">
        Not a substitute for professional clinical judgment. All recommendations require independent
        clinician review.
      </span>
    </div>
  );
}
