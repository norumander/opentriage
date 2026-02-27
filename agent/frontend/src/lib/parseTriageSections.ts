/** Parse a triage markdown response into discrete sections. */

export interface TriageSection {
  id: string;
  title: string;
  content: string;
}

export type UrgencyLevel = "emergent" | "urgent" | "semi-urgent" | "non-urgent";

const CDS_DISCLAIMER_RE = /\n---\n\*This is decision support[\s\S]*?\*\s*$/;

/** Split markdown at `## ` boundaries into section objects. */
export function parseTriageSections(markdown: string): TriageSection[] {
  // Strip trailing CDS disclaimer — the UI renders its own
  const cleaned = markdown.replace(CDS_DISCLAIMER_RE, "").trim();

  const parts = cleaned.split(/^## /m).filter(Boolean);

  if (parts.length === 0) {
    return [{ id: "triage-assessment", title: "Triage Assessment", content: cleaned }];
  }

  // If the first chunk has no heading it's preamble text before the first ##
  const firstHasHeading = cleaned.startsWith("## ");

  return parts.map((part, i) => {
    if (i === 0 && !firstHasHeading) {
      return { id: "triage-assessment", title: "Triage Assessment", content: part.trim() };
    }
    const newlineIdx = part.indexOf("\n");
    const title = newlineIdx === -1 ? part.trim() : part.slice(0, newlineIdx).trim();
    const content = newlineIdx === -1 ? "" : part.slice(newlineIdx + 1).trim();
    const id = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
    return { id, title, content };
  });
}

/** Extract urgency level from the sections list. */
export function extractUrgencyLevel(sections: TriageSection[]): UrgencyLevel | null {
  const urgencySection = sections.find(
    (s) => s.title.toLowerCase().includes("urgency"),
  );
  if (!urgencySection) return null;

  const text = (urgencySection.title + " " + urgencySection.content).toLowerCase();

  if (text.includes("emergent") && !text.includes("non-emergent")) return "emergent";
  if (text.includes("urgent") && !text.includes("semi-urgent") && !text.includes("non-urgent")) {
    return "urgent";
  }
  if (text.includes("semi-urgent")) return "semi-urgent";
  if (text.includes("non-urgent") || text.includes("non-emergent")) return "non-urgent";

  return null;
}
