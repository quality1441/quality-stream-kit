(function () {
  var DEFAULT_COLORS = ["#e06aa8", "#e2ac2b", "#49b7ef"];
  var SHOWS = ["individually", "together", "both"];
  var WHERES = ["center", "float", "both"];
  var EFFECTS = ["letters", "line", "solid", "pulse"];
  var EFFECT_ALIASES = { glow: "pulse" };
  var SHAPES = ["circle", "square", "triangle", "diamond", "pentagon", "hexagon", "star"];
  var DEFAULT_SHAPES = ["circle", "square", "triangle"];

  function hex(value) {
    var text = String(value || "").trim();
    if (/^#[0-9a-fA-F]{3}$/.test(text)) {
      text = "#" + text.charAt(1) + text.charAt(1) + text.charAt(2) + text.charAt(2) + text.charAt(3) + text.charAt(3);
    }
    if (!/^#[0-9a-fA-F]{6}$/.test(text)) return "";
    return text.toLowerCase();
  }

  function flag(value, fallback) {
    if (typeof value === "boolean") return value;
    if (typeof value === "string") {
      var word = value.trim().toLowerCase();
      if (word === "true" || word === "on" || word === "yes" || word === "1") return true;
      if (word === "false" || word === "off" || word === "no" || word === "0") return false;
    }
    return fallback;
  }

  function count(value, fallback, limit) {
    var number = parseInt(value, 10);
    if (isNaN(number)) number = fallback;
    if (number < 0) number = 0;
    if (number > limit) number = limit;
    return number;
  }

  var raw = (window.QAULITY_CONFIG && window.QAULITY_CONFIG.theme) || {};
  var colors = [];
  if (Array.isArray(raw.colors)) {
    raw.colors.forEach(function (item) {
      var color = hex(item);
      if (color && colors.length < 8) colors.push(color);
    });
  }
  if (!colors.length) colors = DEFAULT_COLORS.slice();

  var shapes = [];
  if (raw.shapes == null) shapes = DEFAULT_SHAPES.slice();
  else if (Array.isArray(raw.shapes)) {
    raw.shapes.forEach(function (item) {
      var name = String(item || "").trim().toLowerCase();
      if (SHAPES.indexOf(name) >= 0 && shapes.indexOf(name) < 0) shapes.push(name);
    });
  }

  var show = String(raw.shapeShow || "both").trim().toLowerCase();
  if (SHOWS.indexOf(show) < 0) show = "both";
  var where = String(raw.shapeWhere || "both").trim().toLowerCase();
  if (WHERES.indexOf(where) < 0) where = "both";
  var playing = String(raw.nowPlaying || "letters").trim().toLowerCase();
  if (EFFECT_ALIASES[playing]) playing = EFFECT_ALIASES[playing];
  if (EFFECTS.indexOf(playing) < 0) playing = "letters";
  var seconds = parseFloat(raw.shapeCycleSeconds);
  if (isNaN(seconds)) seconds = 10;
  if (seconds < 2) seconds = 2;
  if (seconds > 120) seconds = 120;

  var theme = {
    colors: colors,
    colorWheel: flag(raw.colorWheel, true),
    useThemeColors: flag(raw.useThemeColors, false),
    background: hex(raw.background) || "#07080a",
    backgroundOpacity: (function () {
      var value = parseFloat(raw.backgroundOpacity);
      if (isNaN(value)) value = 100;
      if (value < 0) value = 0;
      if (value > 100) value = 100;
      return value;
    })(),
    nameColor: hex(raw.nameColor) || "#ffffff",
    markColor: hex(raw.markColor) || "#ffffff",
    sceneNameColor: hex(raw.sceneNameColor) || hex(raw.lineColor) || "#ffffff",
    taglineColor: hex(raw.taglineColor) || "#ffffff",
    shapes: shapes,
    shapeShow: show,
    shapeCycle: flag(raw.shapeCycle, true),
    shapeSpin: flag(raw.shapeSpin, true),
    shapeWhere: where,
    shapeCycleSeconds: seconds,
    shapeExtrude: flag(raw.shapeExtrude, false),
    shapeTilt: flag(raw.shapeTilt, false),
    shapeBevel: flag(raw.shapeBevel, false),
    collision: flag(raw.collision, true),
    collisionClear: flag(raw.collisionClear, true),
    orbs: flag(raw.orbs, true),
    orbCount: count(raw.orbCount, 9, 24),
    orbRandom: flag(raw.orbRandom, false),
    motes: flag(raw.motes, true),
    moteCount: count(raw.moteCount, 22, 80),
    glow: flag(raw.glow, true),
    nowPlaying: playing
  };
  window.QAULITY_THEME = theme;

  (function applyLayoutChrome() {
    var layout = document.body && document.body.getAttribute("data-layout");
    if (!layout) return;
    var cfg = window.QAULITY_CONFIG || {};
    var chatCfg = cfg.layoutChat || {};
    var gameCfg = cfg.layoutGame || {};
    var showChat = chatCfg[layout] !== false;
    var showGame = gameCfg[layout] !== false;
    var column = document.querySelector(".chat-column");
    var well = document.querySelector(".game-well");
    if (column) {
      if (showChat) {
        column.hidden = false;
        column.removeAttribute("hidden");
        document.body.classList.remove("no-chat");
      } else {
        column.hidden = true;
        document.body.classList.add("no-chat");
      }
    }
    if (well) {
      if (showGame) {
        well.hidden = false;
        well.removeAttribute("hidden");
        document.body.classList.remove("no-game");
      } else {
        well.hidden = true;
        document.body.classList.add("no-game");
      }
    }
  })();

  function rgba(color, alpha) {
    var n = parseInt(color.slice(1), 16);
    var r = (n >> 16) & 255;
    var g = (n >> 8) & 255;
    var b = n & 255;
    return "rgba(" + r + "," + g + "," + b + "," + alpha + ")";
  }

  var root = document.documentElement;
  var stageAlpha = Math.max(0, Math.min(100, theme.backgroundOpacity)) / 100;
  root.style.setProperty(
    "--stage-bg",
    stageAlpha >= 1 ? theme.background : rgba(theme.background, stageAlpha)
  );
  function paletteAt(index) {
    return theme.colors[index % theme.colors.length];
  }
  if (theme.useThemeColors) {
    root.style.setProperty("--brand-name", paletteAt(0));
    root.style.setProperty("--brand-mark", paletteAt(1));
    root.style.setProperty("--brand-scene-name", paletteAt(2));
    root.style.setProperty("--brand-tagline", paletteAt(3));
  } else {
    root.style.setProperty("--brand-name", theme.nameColor);
    root.style.setProperty("--brand-mark", theme.markColor);
    root.style.setProperty("--brand-scene-name", theme.sceneNameColor);
    root.style.setProperty("--brand-tagline", theme.taglineColor);
  }
  theme.colors.forEach(function (color, index) {
    root.style.setProperty("--theme-" + index, color);
  });
  root.style.setProperty("--theme-0", theme.colors[0]);

  function classic(list) {
    return list.length === 3 && list[0] === "#e06aa8" && list[1] === "#e2ac2b" && list[2] === "#49b7ef";
  }

  function wheelStops(list) {
    var parts = [];
    var step = 100 / list.length;
    for (var i = 0; i < list.length; i += 1) {
      parts.push({ pct: i * step, color: list[i] });
      parts.push({ pct: i * step + step * 0.55, color: list[i] });
    }
    parts.push({ pct: 100, color: list[0] });
    return parts;
  }

  function paint(stops, body) {
    return stops.map(function (stop) {
      var pct = Math.round(stop.pct * 1000) / 1000;
      return pct + "%{" + body(stop.color) + "}";
    }).join("");
  }

  var sheet = document.getElementById("theme-motion");
  if (!sheet) {
    sheet = document.createElement("style");
    sheet.id = "theme-motion";
    document.head.appendChild(sheet);
  }

  var rules = [];
  var flat = !theme.colorWheel || theme.colors.length < 2;
  var stock = theme.colorWheel && classic(theme.colors);
  if (!stock) {
    var stops = flat
      ? [{ pct: 0, color: theme.colors[0] }, { pct: 100, color: theme.colors[0] }]
      : wheelStops(theme.colors);
    rules.push("@keyframes border-breathe{" + paint(stops, function (color) {
      return "border-color:" + color;
    }) + "}");
    rules.push("@keyframes bar-breathe{" + paint(stops, function (color) {
      return "background-color:" + color;
    }) + "}");
    rules.push("@keyframes geo-hue{" + paint(stops, function (color) {
      return "color:" + color;
    }) + "}");
    rules.push("@keyframes arc-a{" + paint(stops, function (color) {
      return "border-top-color:" + color + ";border-left-color:" + rgba(color, 0.4);
    }) + "}");
    rules.push("@keyframes arc-b{" + paint(stops, function (color) {
      return "border-bottom-color:" + color + ";border-right-color:" + rgba(color, 0.28);
    }) + "}");
  }

  var glow = document.querySelector(".glow");
  if (glow && !theme.glow) glow.style.display = "none";
  if (glow && theme.glow && !classic(theme.colors)) {
    var spots = [
      ["30% 42%", "68% 62%"],
      ["18% 28%", "74% 72%"],
      ["32% 50%", "64% 56%"]
    ];
    ["glow-a", "glow-b", "glow-c"].forEach(function (name, index) {
      var layer = glow.querySelector("." + name);
      if (!layer) return;
      var color = theme.colors[index % theme.colors.length];
      var pair = spots[index];
      layer.style.background =
        "radial-gradient(ellipse at " + pair[0] + ", " + rgba(color, 0.55) + ", transparent 50%)," +
        "radial-gradient(ellipse at " + pair[1] + ", " + rgba(color, 0.28) + ", transparent 58%)";
    });
  }
  sheet.textContent = rules.join("");
})();
