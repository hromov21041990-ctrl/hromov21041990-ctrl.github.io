"""VK Ads pixels supplied by PelletsGrupp; both share one Top.Mail.Ru loader."""

HEAD = '''<!-- Top.Mail.Ru counter -->
<script type="text/javascript">
(() => {
if (!['pelletsgrupp.ru', 'www.pelletsgrupp.ru'].includes(location.hostname)) return;
var _tmr = window._tmr || (window._tmr = []);
_tmr.push({id: "3623849", type: "pageView", start: (new Date()).getTime()});
_tmr.push({id: "3829164", type: "pageView", start: (new Date()).getTime()});
(function (d, w, id) {
  if (d.getElementById(id)) return;
  var ts = d.createElement("script"); ts.type = "text/javascript"; ts.async = true; ts.id = id;
  ts.src = "https://top-fwz1.mail.ru/js/code.js";
  var f = function () {var s = d.getElementsByTagName("script")[0]; s.parentNode.insertBefore(ts, s);};
  if (w.opera == "[object Opera]") { d.addEventListener("DOMContentLoaded", f, false); } else { f(); }
})(document, window, "tmr-code");
})();
</script>
<!-- /Top.Mail.Ru counter -->'''

FALLBACK = ''
