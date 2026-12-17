import type { ReactNode } from 'react';

export function StatusNotice({ kind, title, children }: {
  kind: 'loading' | 'empty' | 'error' | 'partial'; title: string; children: ReactNode;
}) {
  return <div className={`notice notice-${kind}`} role={kind === 'error' ? 'alert' : 'status'} aria-busy={kind === 'loading'}>
    <strong>{title}</strong><p>{children}</p>
  </div>;
}
