// Last-resort message, for when the page's main script never starts (it failed
// to download, or the browser is too old for JavaScript modules). Plain ES5 on
// purpose. pages.js sets window.clubStarted as soon as it runs; if the real
// script arrives late after all, it simply replaces this message.
(function () {
  var WAIT_MS = 20000;
  setTimeout(function () {
    if (window.clubStarted) return;
    var busy = document.querySelectorAll('[aria-busy="true"]');
    for (var i = 0; i < busy.length; i++) {
      var box = document.createElement('div');
      box.className = 'notice notice-error';
      box.setAttribute('role', 'alert');
      var p = document.createElement('p');
      p.appendChild(document.createTextNode('This part of the page did not load. Check your connection, then '));
      var a = document.createElement('a');
      a.href = location.href;
      a.appendChild(document.createTextNode('reload the page'));
      p.appendChild(a);
      p.appendChild(document.createTextNode('. If it keeps happening, try another browser.'));
      box.appendChild(p);
      busy[i].removeAttribute('aria-busy');
      var kids = busy[i].childNodes;
      for (var k = kids.length - 1; k >= 0; k--) {
        if (kids[k].nodeName !== 'H1') busy[i].removeChild(kids[k]); // keep the page heading
      }
      busy[i].appendChild(box);
    }
  }, WAIT_MS);
})();
