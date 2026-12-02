"use client";

import { useState } from "react";
import { AlertTriangle, ExternalLink, RotateCcw } from "lucide-react";

const DEFAULT_DOCS_URL =
  "https://github.com/arvarik/bmas/blob/main/docs/OPERATIONS.md";

export function ActionableError({
  component,
  cause,
  timestamp,
  onRetry,
  docsUrl = DEFAULT_DOCS_URL,
  compact = false,
}: {
  component: string;
  cause: string;
  timestamp?: string;
  onRetry?: () => void;
  docsUrl?: string;
  compact?: boolean;
}) {
  const [defaultTimestamp] = useState(() => new Date().toISOString());
  const effectiveTimestamp = timestamp ?? defaultTimestamp;
  return (
    <div className={`actionable-error ${compact ? "actionable-error--compact" : ""}`} role="alert">
      <AlertTriangle size={18} aria-hidden="true" />
      <div className="actionable-error__body">
        <strong>{component} failed</strong>
        <p>{cause}</p>
        <time dateTime={effectiveTimestamp}>{new Date(effectiveTimestamp).toLocaleString()}</time>
      </div>
      <div className="actionable-error__actions">
        {onRetry ? (
          <button type="button" onClick={onRetry}>
            <RotateCcw size={13} /> Retry
          </button>
        ) : null}
        <a href={docsUrl} target="_blank" rel="noreferrer">
          Documentation <ExternalLink size={12} />
        </a>
      </div>
    </div>
  );
}
