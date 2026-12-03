// Site half of the GetCourse metrika_client_id integration.
(() => {
  'use strict';
  const installed = Symbol.for('azvdnv.client-id');
  if (window[installed]) return;
  window[installed] = true;
  const {counter, consent, wrapper} = document.currentScript.dataset;
  const origin = 'https://agkedu.getcourse.ru';
  // Both webinar placements have a same-origin registration wrapper.
  // The widget sends its request to that window, but Metrika runs on the landing.
  let site = window;
  if (wrapper) {
    try {
      if (parent === window || parent.location.origin !== location.origin) return;
      site = parent;
    } catch { return; }
  }
  const accepted = () => site.document.cookie.split(';').some(c => c.trim() === consent + '=accepted');
  const attached = source => source && Array.from(document.querySelectorAll('iframe'))
    .some(frame => frame.contentWindow === source);
  const waiting = new Set();
  let reading = false;
  let clientId;
  function send() {
    for (const source of waiting) if (!attached(source)) waiting.delete(source);
    if (!waiting.size || !accepted()) return;
    if (clientId) {
      for (const source of waiting) {
        source.postMessage({type:'azvdnv:client-id', clientId}, origin);
      }
      waiting.clear();
    } else if (!reading && typeof site.ym === 'function') {
      reading = true;
      site.ym(Number(counter), 'getClientID', value => {
        reading = false;
        if (accepted() && typeof value === 'string' && /^\d+$/.test(value)) {
          clientId = value;
          send();
        }
      });
    }
  }
  window.addEventListener('message', event => {
    if (event.origin !== origin || event.data?.type !== 'azvdnv:request-client-id' || !attached(event.source)) return;
    waiting.add(event.source);
    send();
  });
  // Also handle consent given after the widget's own retries have stopped.
  const afterConsent = () => setTimeout(send, 0);
  const onClick = event => {
    if (event.target.closest?.('[data-accept],[data-premium-accept]')) afterConsent();
  };
  site.addEventListener('agk:cookie-consent', afterConsent);
  site.document.addEventListener('click', onClick, true);
  window.addEventListener('pagehide', event => {
    if (event.persisted) return;
    waiting.clear();
    site.removeEventListener('agk:cookie-consent', afterConsent);
    site.document.removeEventListener('click', onClick, true);
  });
})();
