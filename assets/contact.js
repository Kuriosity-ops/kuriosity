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
    ['k-wa-inline', 'k-wa-float'].forEach(function (id) { var a = document.getElementById(id); a.href = hello; a.hidden = false; });
  }
  if (C.EMAIL) { var e = document.getElementById('k-email'); e.href = 'mailto:' + C.EMAIL; e.textContent = C.EMAIL; e.hidden = false; }
  var form = document.getElementById('k-form'), f = form.elements, status = document.getElementById('k-status'), btn = document.getElementById('k-send');
  function say(msg, ok) { status.textContent = msg; status.style.color = ok ? '#2B7A2B' : '#9A3412'; }
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var d = { name: f.name.value.trim(), business: f.business.value.trim(), contact: f.contact.value.trim(), service: f.service.value, message: f.message.value.trim() };
    if (!d.name || !d.contact) { say('Please add your name and an email or phone number so we can reply.', false); (d.name ? f.contact : f.name).focus(); return; }
    if (form.getAttribute('data-page')) d.message = '[' + form.getAttribute('data-page') + ' page] ' + d.message;
    var toSheet = C.SHEET_URL ? fetch(C.SHEET_URL, { method: 'POST', mode: 'no-cors', body: new URLSearchParams(d) }).then(function () { return true; }, function () { return false; }) : Promise.resolve(false);
    var text = 'Hi Kuriosity! I\'m ' + d.name + (d.business ? ' from ' + d.business : '') + ' (' + d.contact + ').\nI need help with: ' + d.service + (d.message ? '\n' + d.message : '');
    function viaWhatsApp() { window.open(waBase + '?text=' + encodeURIComponent(text), '_blank', 'noopener'); say('WhatsApp is opening with your message. Just press send.', true); }
    if (C.EMAIL) {
      btn.disabled = true; btn.textContent = 'Sending…';
      fetch('https://formsubmit.co/ajax/' + encodeURIComponent(C.EMAIL), {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ name: d.name, business: d.business, 'email or phone': d.contact, service: d.service, message: d.message, _subject: 'New enquiry from the Kuriosity website', _template: 'table', _captcha: 'false' })
      }).then(function (r) { if (!r.ok) throw new Error(); return r.json(); }).then(function (j) { if (j && String(j.success) === 'false') { say(j.message || 'Please try again in a moment.', false); return; } form.reset(); say('Thank you, ' + d.name + '! We got your message and will get back to you soon.', true); })
        .catch(function () { if (waBase) viaWhatsApp(); else say('Sorry, that didn’t go through. Please try again in a moment.', false); })
        .then(function () { btn.disabled = false; btn.textContent = 'Send message'; });
    } else if (C.SHEET_URL) {
      btn.disabled = true; btn.textContent = 'Sending…';
      toSheet.then(function (ok) { if (ok) { form.reset(); say('Thank you, ' + d.name + '! We got your message and will get back to you soon.', true); } else if (waBase) viaWhatsApp(); else say('Sorry, that didn’t go through. Please try again in a moment.', false); btn.disabled = false; btn.textContent = 'Send message'; });
    } else if (waBase) { viaWhatsApp(); }
    else { say('Thanks for your interest! Our contact form is being set up. Please check back very soon.', false); }
  });
})();
