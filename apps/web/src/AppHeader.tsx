import type { ReactNode } from 'react';

/** Shared Concept B identity for authentication, projects and both study contexts. */
export function AppHeader({ classification = 'PROJECT WORKSPACE', synthetic = false, children }: {
  classification?: string; synthetic?: boolean; children?: ReactNode;
}) {
  return <header className="app-header project-workspace-header">
    <div><div className="brand"><span aria-hidden="true">◉</span> THERMA</div>
      <a href={synthetic ? '/?workspace=projects' : '/?demo=synthetic'}>{synthetic ? 'Project workspace' : 'Synthetic demo'}</a></div>
    <span className="demo-label">{classification}</span>{children}
  </header>;
}
