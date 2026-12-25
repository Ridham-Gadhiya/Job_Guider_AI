import type { ReactNode } from "react";

export function LoadingState({ message = "Loading…" }: { message?: string }) {
  return (
    <div className="state-box" role="status">
      <div className="spinner" aria-hidden="true" />
      <p>{message}</p>
    </div>
  );
}

export function JobListSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="jobs-list" role="status" aria-label="Loading jobs">
      {Array.from({ length: count }).map((_, idx) => (
        <div key={idx} className="skeleton-card" aria-hidden="true">
          <div className="skeleton-line w-60" />
          <div className="skeleton-line w-40" />
          <div className="skeleton-line w-90" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  message,
  action,
}: {
  title: string;
  message: string;
  action?: ReactNode;
}) {
  return (
    <div className="state-box">
      <h3>{title}</h3>
      <p style={{ marginBottom: action ? 14 : 0 }}>{message}</p>
      {action}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="state-box" role="alert">
      <h3>Something went wrong</h3>
      <p>{message}</p>
    </div>
  );
}
