/* Kurio: Kuriosity's website chat assistant.
   A free, rule-based helper (no paid AI). It answers common questions and passes leads
   to the CRM sheet + email using the settings in /assets/contact.js (KURIOSITY). */
(function () {
  var C = window.KURIOSITY || {};
  var WA = C.WHATSAPP ? 'https://wa.me/' + C.WHATSAPP.replace(/\D/g, '') : '';
  var PAGE = (location.pathname.replace(/^\/|\.html$/g, '') || 'home');

  var MENU = ['Our services', 'Cost & free quote', 'How it works', 'How soon are results?', 'Get a free audit'];
  if (WA) MENU.push('Chat on WhatsApp');

  var A = {
    hello: 'Hi! I’m Kurio, Kuriosity’s automated assistant. I can answer quick questions or get you a free mini audit. What would you like to know?',
    services: 'We only do digital marketing:\n• Social media management and reels\n• Meta ads (Facebook and Instagram) and Google ads\n• SEO and Google Business Profile\n• WhatsApp marketing\nWhich one interests you?',
    social: 'We plan, design and post your Instagram and Facebook content, including reels, and help you reply to comments and DMs. You approve everything first.\nMore: <a href="/social-media">Social media page</a>',
    ads: 'We run Facebook, Instagram and Google ads aimed at real enquiries, not just likes. You keep your own ad accounts, and we report every rupee in plain language.\nMore: <a href="/ads">Ads page</a>',
    seo: 'We help you show up on Google Search and Maps: Google Business Profile setup, reviews, local keywords and fixes on your existing website.\nMore: <a href="/seo">SEO page</a>',
    whatsapp: 'We run WhatsApp broadcasts, offers and follow-ups that bring past customers back to buy again.',
    pricing: 'There are no fixed packages. Every business gets its own quote, based on your goals and budget, with no long contracts. Ad spend (for Meta or Google) is paid directly to them, separate from our fee.\nIt starts with a free mini audit and quote. Want one?',
    how: '1. Free mini audit of your current marketing\n2. A simple plan with goals you approve\n3. We create and run everything\n4. A monthly report in plain language, and we keep improving',
    time: 'Better-looking content shows up right away. Ads can bring enquiries within the first few weeks. Social media growth and SEO usually build over 2 to 6 months.',
    contract: 'No long contracts. Plans run month to month, and you can pause or change them anytime.',
    website: 'We don’t build websites. We focus on marketing and can improve the SEO of the website you already have.',
    email: 'We don’t offer email marketing. For staying in touch with customers we use WhatsApp marketing instead.',
    where: 'We work with businesses across India, and all our work can be done online. Meetings are on call or video.',
    human: 'I’m an automated assistant. A real person from Kuriosity will reply when you leave your details, or you can message us on WhatsApp right away.',
    thanks: 'You’re welcome! Anything else I can help with?',
    unknown: 'Good question! I’m a simple assistant, so I may not know that one. Leave your details and the team will answer you personally' + (WA ? ', or message us on WhatsApp.' : '.')
  };
  var RULES = [
    [/\b(hi|hello|hey|namaste|namaskaram)\b/, 'hi'],
    [/(price|pricing|cost|charge|fee|rate|budget|how much|package|plan|kitna|entha)/, 'pricing'],
    [/(audit|free|quote|start|interested|book|call me|contact me|sign ?up|get started)/, 'lead'],
    [/(how long|when|results|time|soon|fast|quick|days|months)/, 'time'],
    [/(whats ?app|wa\b|broadcast)/, 'whatsapp'],
    [/(reel|instagram|insta|facebook|social|post|content|follower)/, 'social'],
    [/(\bads?\b|advert|meta|google ads|campaign|boost|ppc|lead gen)/, 'ads'],
    [/(seo|google|maps?|rank|search|review|business profile|gmb|gbp)/, 'seo'],
    [/(process|how .*work|steps|procedure)/, 'how'],
    [/(contract|cancel|pause|lock)/, 'contract'],
    [/(website|web ?site|web design|landing page|develop)/, 'website'],
    [/(email|newsletter|mail)/, 'email'],
    [/(where|location|city|office|based|hyderabad|telangana|india)/, 'where'],
    [/(human|real person|agent|are you (a )?bot|robot|ai)/, 'human'],
    [/(service|offer|what do you do|help with)/, 'services'],
    [/(thank|thanks|ok|okay|great|cool)/, 'thanks']
  ];

  var asked = [], lead = null, step = null;
  var el = function (tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

  var launch = el('button', 'kc-launch', '<span class="kc-dot" aria-hidden="true"></span>Ask Kurio');
  launch.type = 'button'; launch.setAttribute('aria-expanded', 'false'); launch.setAttribute('aria-controls', 'kc-panel');
  var panel = el('div', 'kc-panel'); panel.id = 'kc-panel'; panel.hidden = true;
  panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'Chat with Kurio, Kuriosity’s automated assistant');
  panel.innerHTML = '<div class="kc-head"><svg width="34" height="34" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#F7F3EA"></rect><path d="M11 8 V24 M21.5 8 L12.5 16.5 L21.5 24" fill="none" stroke="#16181D" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"></path><circle cx="24" cy="9" r="2.6" fill="#8FD14F"></circle></svg><div><b>Kurio</b><small>Automated assistant · replies instantly</small></div><button type="button" class="kc-close" aria-label="Close chat">×</button></div>' +
    '<div class="kc-log" aria-live="polite"></div>' +
    '<form class="kc-form"><label class="kc-sr" for="kc-input">Type your message</label><input id="kc-input" autocomplete="off" placeholder="Type a question…"><button type="submit" aria-label="Send"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"></path></svg></button></form>';
  document.body.appendChild(panel); document.body.appendChild(launch);
  var log = panel.querySelector('.kc-log'), input = panel.querySelector('input'), started = false;

  function scroll() { log.scrollTop = log.scrollHeight; }
  function bot(html) { log.appendChild(el('div', 'kc-msg kc-bot', html)); scroll(); }
  function me(text) { var m = el('div', 'kc-msg kc-me'); m.textContent = text; log.appendChild(m); scroll(); }
  function chips(list) {
    var old = log.querySelector('.kc-chips:last-child'); if (old) old.remove();
    var box = el('div', 'kc-chips');
    list.forEach(function (label) {
      var b;
      if (label === 'Chat on WhatsApp') { b = el('a', 'kc-chip', label); b.href = waLink(); b.target = '_blank'; b.rel = 'noopener'; }
      else { b = el('button', 'kc-chip', label); b.type = 'button'; b.addEventListener('click', function () { box.remove(); handle(label, true); }); }
      box.appendChild(b);
    });
    log.appendChild(box); scroll();
  }
  function waLink() {
    var t = 'Hi Kuriosity! I was chatting with Kurio on your website' + (asked.length ? ' about: ' + asked.slice(-3).join(', ') : '') + '.';
    return WA + '?text=' + encodeURIComponent(t);
  }
  function after() { chips(MENU); }

  function open() {
    panel.hidden = false; launch.setAttribute('aria-expanded', 'true');
    if (!started) { started = true; bot(A.hello); after(); }
    setTimeout(function () { input.focus(); }, 30);
  }
  function close() { panel.hidden = true; launch.setAttribute('aria-expanded', 'false'); launch.focus(); }
  launch.addEventListener('click', function () { panel.hidden ? open() : close(); });
  panel.querySelector('.kc-close').addEventListener('click', close);
  panel.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  document.querySelectorAll('a[href="#chat"]').forEach(function (a) { a.addEventListener('click', function (e) { e.preventDefault(); open(); }); });

  panel.querySelector('form').addEventListener('submit', function (e) {
    e.preventDefault(); var v = input.value.trim(); if (!v) return; input.value = ''; handle(v, false);
  });

  var LEAD_SERVICES = ['Social media management', 'Content and reels', 'Meta or Google ads', 'SEO and Google Business Profile', 'Not sure yet'];

  function handle(text, fromChip) {
    me(text);
    var old = log.querySelector('.kc-chips'); if (old) old.remove();
    if (step) return leadStep(text);
    var t = text.toLowerCase(), key = null;
    var direct = { 'our services': 'services', 'cost & free quote': 'pricing', 'how it works': 'how', 'how soon are results?': 'time', 'get a free audit': 'lead',
      'social media': 'social', 'ads': 'ads', 'seo & google': 'seo', 'whatsapp marketing': 'whatsapp', 'yes, free audit': 'lead', 'back to menu': 'menu' };
    key = direct[t] || null;
    if (!key) for (var i = 0; i < RULES.length; i++) if (RULES[i][0].test(t)) { key = RULES[i][1]; break; }
    if (!fromChip) asked.push(text.slice(0, 80)); else if (key && key !== 'lead' && key !== 'menu') asked.push(text);
    setTimeout(function () { reply(key || 'unknown'); }, 250);
  }

  function reply(key) {
    if (key === 'lead') return startLead();
    if (key === 'menu') { bot('Sure. What else would you like to know?'); return after(); }
    if (key === 'hi') { bot('Hello! 👋 What would you like to know?'.replace(' 👋', '')); return after(); }
    bot(A[key]);
    if (key === 'services') return chips(['Social media', 'Ads', 'SEO & Google', 'WhatsApp marketing', 'Back to menu']);
    if (key === 'pricing' || key === 'social' || key === 'ads' || key === 'seo' || key === 'whatsapp' || key === 'unknown' || key === 'human')
      return chips(['Yes, free audit'].concat(WA ? ['Chat on WhatsApp'] : [], ['Back to menu']));
    after();
  }

  function startLead() {
    lead = { name: '', business: '', contact: '', service: '', message: '' };
    step = 'name'; bot('Great! A few quick questions so the team can prepare your free mini audit.\nWhat’s your name?');
  }
  function leadStep(v) {
    setTimeout(function () {
      if (step === 'name') { lead.name = v.slice(0, 80); step = 'business'; bot('Nice to meet you, ' + esc(lead.name) + '! What’s your business called? (Type “skip” if you’d rather not say.)'); return; }
      if (step === 'business') { lead.business = /^skip$/i.test(v) ? '' : v.slice(0, 120); step = 'contact'; bot('What’s the best phone number or email to reach you?'); return; }
      if (step === 'contact') {
        var digits = v.replace(/\D/g, '');
        if (v.indexOf('@') < 0 && digits.length < 10) { bot('That doesn’t look complete. Please type a phone number (10 digits) or an email address.'); return; }
        lead.contact = v.slice(0, 120); step = 'service'; bot('What do you need help with most?'); chips(LEAD_SERVICES.map(function (s) { return s; })); return;
      }
      if (step === 'service') { lead.service = LEAD_SERVICES.indexOf(v) > -1 ? v : 'Not sure yet'; if (LEAD_SERVICES.indexOf(v) < 0) lead.message = v; step = 'note'; bot('Anything else we should know? A goal, a deadline, or your budget. (Or type “no”.)'); return; }
      if (step === 'note') { if (!/^(no|nope|nothing|skip)$/i.test(v)) lead.message = (lead.message ? lead.message + ' · ' : '') + v.slice(0, 600); step = null; send(); }
    }, 250);
  }
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function send() {
    var msg = '[Website chat · ' + PAGE + ' page] ' + (lead.message || '') + (asked.length ? ' | Asked about: ' + asked.slice(-5).join('; ') : '');
    var data = { name: lead.name, business: lead.business, contact: lead.contact, service: lead.service, message: msg, source: 'Website chat' };
    var jobs = [];
    if (C.SHEET_URL) jobs.push(fetch(C.SHEET_URL, { method: 'POST', mode: 'no-cors', body: new URLSearchParams(data) }).then(function () { return true; }, function () { return false; }));
    if (C.EMAIL) jobs.push(fetch('https://formsubmit.co/ajax/' + encodeURIComponent(C.EMAIL), { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({ name: data.name, business: data.business, 'email or phone': data.contact, service: data.service, message: msg, _subject: 'New chat lead from the Kuriosity website', _template: 'table', _captcha: 'false' }) })
      .then(function (r) { return r.ok; }, function () { return false; }));
    bot('Sending your details…');
    Promise.all(jobs).then(function (res) {
      log.lastChild.remove();
      if (res.some(Boolean)) bot('Thank you, ' + esc(lead.name) + '! Your details are with the Kuriosity team. They’ll get back to you soon with your free mini audit.' + (WA ? '\nIn a hurry? Message us on WhatsApp too.' : ''));
      else bot('Sorry, something went wrong sending your details.' + (WA ? ' Please message us on WhatsApp instead.' : ' Please use the contact form on this page.'));
      chips((WA ? ['Chat on WhatsApp'] : []).concat(['Back to menu']));
    });
  }
})();
