// Act IV private room tab. Keep the existing Supabase client/session; never a second login.
import { sb } from './auth.js';
import { RAIL } from './state.js';
const KEY = 'ss_roundtable_invite_v1';
const valid = code => /^[A-Za-z0-9_-]{43}$/.test(code || '');
let invite = null, frame = null, authenticatedAccount = null;
try {
  const hash = new URLSearchParams(location.hash.slice(1));
  const raw = hash.get('rtinvite');
  if (raw !== null) {
    // Fragments never go to the server. Scrub immediately and keep the pending invite
    // only in this browser tab, through the regular login flow.
    if (valid(raw)) {
      invite = { code: raw, expires: Date.now()+24*60*60*1000 };
      sessionStorage.setItem(KEY, JSON.stringify(invite));
    }
    hash.delete('rtinvite');
    history.replaceState(history.state, '', location.pathname + location.search +
      (hash.toString() ? '#' + hash.toString() : ''));
  } else {
    invite = JSON.parse(sessionStorage.getItem(KEY) || 'null');
  }
} catch (_) { /* private browsing may deny session storage */ }
export function hasRoundtableInvite() {
  return !!(invite && valid(invite.code) && invite.expires > Date.now());
}
function clearInvite() {
  invite = null;
  try { sessionStorage.removeItem(KEY); } catch (_) {}
}
export function initRoundtableView() {
  const host = document.getElementById('view-roundtable');
  if (!host || frame?.isConnected) return;
  frame = document.createElement('iframe');
  frame.title = 'ACT IV: The Round Table';
  frame.src = '/roundtable/';
  frame.referrerPolicy = 'no-referrer';
  frame.style.cssText = 'display:block;width:100%;height:100%;min-height:0;flex:1;border:0;';
  host.replaceChildren(frame);
}
function closeRoundtableView() {
  frame?.remove();
  frame = null;
}
window.closeRoundtableView = closeRoundtableView;
// Same-origin, exact-frame bridge; no token sent in URL, localStorage or postMessage.
window.roundtableSession = {
  async getSession() { return (await sb.auth.getSession()).data.session; },
  onAuthChange(callback) {
    const { data } = sb.auth.onAuthStateChange((event, session) => {
      // No asynchronous Supabase queries in its synchronous auth callback.
      setTimeout(() => callback(event, session?.user?.id || null), 0);
    });
    return () => data.subscription.unsubscribe();
  },
  apiBase: RAIL,
  getInvite() { return hasRoundtableInvite() ? invite.code : null; },
  clearInvite
};
// User signout: remove all room DOM before the next account can use this browser.
sb.auth.onAuthStateChange((event, session) => {
  if (session?.user?.id) authenticatedAccount = session.user.id;
  if (event === 'SIGNED_OUT') {
    closeRoundtableView();
    // checkAuthAndShow signs out an empty session before displaying login. Do not
    // discard a guest's pending link during that first, unauthenticated boot.
    if (authenticatedAccount) clearInvite();
    authenticatedAccount = null;
  }
});
