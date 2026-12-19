/* Kuriosity website: contact form, WhatsApp buttons and CRM link. Used by every page. */
/* ================= SETTINGS =================
   EMAIL: where contact-form messages should arrive, e.g. 'you@gmail.com'
          (the very first message sends you a one-time "Activate" email from FormSubmit; click it once)
   WHATSAPP: your number with country code, digits only, e.g. '919876543210'
   SHEET_URL: the Google Sheets "Web app" link (ends in /exec). Every form message is also added to the Leads tab.
   Leave a value as '' to hide that option. */
var KURIOSITY = {
  SHEET_URL: 'https://script.google.com/macros/s/AKfycbyhg4i5mbJY_X-r2tiU_x903cAMKrL_xQKUXlJXb5p90y0mDod9yTXzVB8DmxXrZ23YAA/exec',
  EMAIL: 's29666963@gmail.com',
  WHATSAPP: '917032514673'
};
/* ===================================================== */
(function () {
  var C = KURIOSITY;
  var y = document.getElementById('k-year'); if (y) y.textContent = new Date().getFullYear();
  var waBase = C.WHATSAPP ? 'https://wa.me/' + C.WHATSAPP.replace(/\D/g, '') : '';
  if (waBase) {
    var hello = waBase + '?text=' + encodeURIComponent('Hi Kuriosity! I found your website and would like to know more.');
    ['k-wa-inline', 'k-wa-float'].forEach(function (id) { var a = document.getElementById(id); if (a) { a.href = hello; a.hidden = false; } });
  }
  if (C.EMAIL && document.getElementById('k-email')) { var e = document.getElementById('k-email'); e.href = 'mailto:' + C.EMAIL; e.textContent = C.EMAIL; e.hidden = false; }
  /* After a successful enquiry: remember a few details and open the thank-you page
     (Google Tag Manager counts a lead there). Used by the form and by Kurio. */
  /* Keep tracking details (gtm_debug for GTM Preview, utm_*, gclid, fbclid) when moving to /thank-you.
     They are saved on the first page a visitor lands on, so they survive clicks between pages. */
  var KEEP = /^(gtm_|utm_|gclid$|gbraid$|wbraid$|fbclid$|msclkid$|_gl$)/;
  try {
    var q = new URLSearchParams(location.search), saved = new URLSearchParams(sessionStorage.getItem('k_params') || ''), any = false;
    q.forEach(function (v, k) { if (KEEP.test(k)) { saved.set(k, v); any = true; } });
    if (any) sessionStorage.setItem('k_params', saved.toString());
  } catch (e) {}
  function keepParams() {
    try { var s = sessionStorage.getItem('k_params'); return s ? '?' + s : ''; } catch (e) { return ''; }
  }
  window.kuriosityThankYou = function (lead) {
    try { sessionStorage.setItem('k_lead', JSON.stringify({ name: lead.name || '', service: lead.service || '', source: lead.source || 'Website form', page: location.pathname })); } catch (e) {}
    location.href = '/thank-you' + keepParams();
  };
  /* Never keep a visitor waiting: if a request is slow, carry on after a few seconds.
     keepalive lets the request finish even after the page moves to /thank-you. */
  function within(p, ms) { return Promise.race([p, new Promise(function (r) { setTimeout(function () { r('slow'); }, ms); })]); }
  window.kuriosityEmail = function (d, subject) {
    if (!C.EMAIL) return Promise.resolve(false);
    return within(fetch('https://formsubmit.co/ajax/' + encodeURIComponent(C.EMAIL), {
      method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({ name: d.name, business: d.business, 'email or phone': d.contact, service: d.service, message: d.message, _subject: subject, _template: 'table', _captcha: 'false' })
    }).then(function (r) { return r.ok ? r.json() : { success: 'false' }; }).then(function (j) { return !(j && String(j.success) === 'false'); }, function () { return false; }), 4000);
  };
  window.kuriosityToSheet = function (d) {
    if (!C.SHEET_URL) return Promise.resolve(false);
    return within(fetch(C.SHEET_URL, { method: 'POST', mode: 'no-cors', keepalive: true, body: new URLSearchParams(d) }).then(function () { return true; }, function () { return false; }), 4000);
  };

  var form = document.getElementById('k-form');
  if (!form) return;
  var f = form.elements, status = document.getElementById('k-status'), btn = document.getElementById('k-send');
  function say(msg, ok) { status.textContent = msg; status.style.color = ok ? '#2B7A2B' : '#9A3412'; }
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var d = { name: f.name.value.trim(), business: f.business.value.trim(), contact: f.contact.value.trim(), service: f.service.value, message: f.message.value.trim() };
    if (!d.name || !d.contact) { say('Please add your name and an email or phone number so we can reply.', false); (d.name ? f.contact : f.name).focus(); return; }
    if (form.getAttribute('data-page')) d.message = '[' + form.getAttribute('data-page') + ' page] ' + d.message;
    var text = 'Hi Kuriosity! I\'m ' + d.name + (d.business ? ' from ' + d.business : '') + ' (' + d.contact + ').\nI need help with: ' + d.service + (d.message ? '\n' + d.message : '');
    function viaWhatsApp() { window.open(waBase + '?text=' + encodeURIComponent(text), '_blank', 'noopener'); say('WhatsApp is opening with your message. Just press send.', true); }
    if (!C.EMAIL && !C.SHEET_URL) { if (waBase) viaWhatsApp(); else say('Thanks for your interest! Our contact form is being set up. Please check back very soon.', false); return; }
    btn.disabled = true; btn.textContent = 'Sending…';
    Promise.all([kuriosityToSheet(d), kuriosityEmail(d, 'New enquiry from the Kuriosity website')]).then(function (res) {
      if (res[0] || res[1]) { say('Thank you, ' + d.name + '! Taking you to the next step…', true); kuriosityThankYou({ name: d.name, service: d.service, source: 'Website form' }); return; }
      btn.disabled = false; btn.textContent = 'Send message';
      if (waBase) viaWhatsApp(); else say('Sorry, that didn’t go through. Please try again in a moment.', false);
    });
  });
})();
