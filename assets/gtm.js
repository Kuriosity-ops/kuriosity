/* Google Tag Manager for every Kuriosity page.
   Paste your container ID below (it looks like GTM-ABC1234). Leave '' to switch tracking off. */
var KURIOSITY_GTM_ID = 'GTM-N7GFPTZM';

(function (id) {
  window.dataLayer = window.dataLayer || [];
  if (!/^GTM-[A-Z0-9]+$/.test(id)) return;
  window.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtm.js?id=' + id;
  document.head.appendChild(s);
})(KURIOSITY_GTM_ID);
