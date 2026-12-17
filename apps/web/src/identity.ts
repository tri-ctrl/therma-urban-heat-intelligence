import Keycloak from 'keycloak-js';

export const identity = new Keycloak({ url: `${window.location.origin}/identity`, realm: 'therma', clientId: 'therma-web' });
let initialization: Promise<boolean> | undefined;
export function initializeIdentity() {
  return initialization ??= identity.init({ onLoad: 'check-sso', pkceMethod: 'S256', checkLoginIframe: false, responseMode: 'query' });
}
export async function accessToken() {
  if (!identity.authenticated) return null;
  await identity.updateToken(30);
  return identity.token ?? null;
}
export const workspaceRedirect = () => `${window.location.origin}/?workspace=projects`;
