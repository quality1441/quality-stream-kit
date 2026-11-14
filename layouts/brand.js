(function () {
  var cfg = window.QAULITY_CONFIG || {};
  var name = document.querySelector(".name");
  if (name && cfg.channelName) {
    name.textContent = "";
    name.appendChild(document.createTextNode(cfg.channelName));
    if (cfg.channelMark) {
      var mark = document.createElement("span");
      mark.className = "tv";
      mark.textContent = cfg.channelMark;
      name.appendChild(mark);
    }
  }
  var tag = document.querySelector(".tag");
  var words = cfg.tagline;
  if (!tag || !words || !words.length) return;
  tag.textContent = "";
  for (var i = 0; i < words.length; i++) {
    if (i) {
      var sep = document.createElement("span");
      sep.className = "sep";
      sep.appendChild(document.createElement("i"));
      tag.appendChild(sep);
    }
    tag.appendChild(document.createTextNode(words[i]));
  }
})();
