(function () {
  "use strict";

  var form = document.getElementById("config-form");
  var statusEl = document.getElementById("status");
  var preview = document.getElementById("preview");
  var previewStack = document.getElementById("preview-stack");
  var previewFrame = document.getElementById("preview-frame");
  var layoutSelect = document.getElementById("preview-layout");
  var overlayChat = document.getElementById("overlay-chat");
  var overlayAlert = document.getElementById("overlay-alert");
  var overlayReward = document.getElementById("overlay-reward");
  var overlayMusic = document.getElementById("overlay-music");
  var togChat = document.getElementById("tog-chat");
  var togAlert = document.getElementById("tog-alert");
  var togReward = document.getElementById("tog-reward");
  var togMusic = document.getElementById("tog-music");
  var togHandles = document.getElementById("tog-handles");
  var togSbReady = document.getElementById("tog-sb-ready");
  var btnFireAlert = document.getElementById("btn-fire-alert");
  var btnFireReward = document.getElementById("btn-fire-reward");
  var btnSbDownload = document.getElementById("btn-sb-download");
  var btnSbCopy = document.getElementById("btn-sb-copy");
  var sbPackStatus = document.getElementById("sb-pack-status");
  var obsDestination = document.getElementById("obs-destination");
  var obsWsHost = document.getElementById("obs-ws-host");
  var obsWsPort = document.getElementById("obs-ws-port");
  var obsWsPassword = document.getElementById("obs-ws-password");
  var obsStatusLine = document.getElementById("obs-status-line");
  var obsActionStatus = document.getElementById("obs-action-status");
  var btnObsScenes = document.getElementById("btn-obs-scenes");
  var btnObsScript = document.getElementById("btn-obs-script");
  var btnObsSaveWs = document.getElementById("btn-obs-save-ws");
  var btnObsDeploy = document.getElementById("btn-obs-deploy");
  var btnObsBrowse = document.getElementById("btn-obs-browse");
  var btnScenesGotoObs = document.getElementById("btn-scenes-goto-obs");
  var obsPollTimer = null;
  var exportParent = document.getElementById("export-parent");
  var exportStatus = document.getElementById("export-status");
  var btnExportKit = document.getElementById("btn-export-kit");
  var btnExportBackup = document.getElementById("btn-export-backup");
  var btnExportOpen = document.getElementById("btn-export-open");
  var lastExportPath = "";
  var btnSave = document.getElementById("btn-save");
  var btnReset = document.getElementById("btn-reset");
  var sectionNav = document.getElementById("section-nav");
  var formDirtyHint = document.getElementById("form-dirty-hint");
  var formScroll = form.querySelector(".form-scroll");
  var handleAlert = document.getElementById("handle-alert");
  var handleReward = document.getElementById("handle-reward");
  var sbUrlList = document.getElementById("sb-alert-urls");
  var alertsSbGate = document.getElementById("alerts-sb-gate");
  var savedSnapshot = "";
  var suppressDirty = false;
  var SB_ALERT_DISABLED =
    "Streamer.bot is not marked ready yet. Open Setup, wire alert actions under Streamer.bot, then check Streamer.bot ready.";
  var SB_ALERT_EVENTS = [
    {
      label: "Twitch Follow",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=follow&name=$urlEncode(%user%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "YouTube Subscriber",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=follow&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "YouTube Member",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=member&platform=youtube&name=$urlEncode(%user%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Sub",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=sub&name=$urlEncode(%user%)$&tier=%tier%&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Resub",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=resub&name=$urlEncode(%user%)$&tier=%tier%&months=%cumulative%&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Raid",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=raid&name=$urlEncode(%user%)$&count=%viewers%&image=$urlEncode(%targetUserProfileImageUrl%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Gift Bomb",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=gift&name=$urlEncode(%user%)$&count=%gifts%&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Gift Sub",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=gift&name=$urlEncode(%user%)$&count=1&recipient=$urlEncode(%recipientUser%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Twitch Cheer",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=cheer&name=$urlEncode(%user%)$&amount=%bits%&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "YouTube Super Chat",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=superchat&name=$urlEncode(%user%)$&amount=$urlEncode(%amount%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "YouTube Gift Membership",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=gift&platform=youtube&name=$urlEncode(%user%)$&count=%count%&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Ko-fi Donation",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=donation&name=$urlEncode(%from%)$&amount=$urlEncode(%amount% %currency%)$&id=$random(1,999999)$"
        );
      },
    },
    {
      label: "Streamlabs Donation",
      path: function (port) {
        return (
          "http://127.0.0.1:" +
          port +
          "/alert.html?type=donation&name=$urlEncode(%donationFrom%)$&amount=$urlEncode(%donationFormattedAmount%)$&id=$random(1,999999)$"
        );
      },
    },
  ];
  var paletteList = document.getElementById("palette-list");
  var btnPaletteAdd = document.getElementById("btn-palette-add");
  var PALETTE_MAX = 8;
  var bust = Date.now();
  var previewScale = 1;
  var CANVAS_W = 2560;
  var CANVAS_H = 1440;
  var alertFireIndex = 0;
  var rewardFireIndex = 0;
  var ALERT_SAMPLES = [
    { type: "follow", name: "Moss" },
    { type: "follow", platform: "youtube", name: "Ada" },
    { type: "sub", name: "Juniper", tier: "2" },
    { type: "resub", name: "Juniper", months: "8" },
    { type: "member", name: "Nia" },
    { type: "raid", name: "Pell", count: "42" },
    { type: "gift", name: "Moss", count: "5" },
    { type: "cheer", name: "Juniper", amount: "500" },
    { type: "superchat", name: "Ada", amount: "$20.00" },
    { type: "donation", name: "Ben", amount: "$10.00" },
  ];
  var REWARD_SAMPLES = [
    { key: "bits", name: "Juniper", platform: "twitch" },
    { key: "donations", name: "Juniper", platform: "youtube" },
    { key: "gifts", name: "Moss", platform: "twitch" },
    { key: "chat", name: "Nia", platform: "youtube" },
  ];

  function setStatus(text, kind) {
    statusEl.textContent = text || "";
    statusEl.className = "status" + (kind ? " " + kind : "");
  }

  function lines(value) {
    return String(value || "")
      .split(/\r?\n/)
      .map(function (item) {
        return item.trim();
      })
      .filter(Boolean);
  }

  function fillLines(name, list) {
    var field = form.elements.namedItem(name);
    if (!field) return;
    field.value = (list || []).join("\n");
  }

  function get(name) {
    return form.elements.namedItem(name);
  }

  function setValue(name, value) {
    var field = get(name);
    if (!field) return;
    if (field.type === "checkbox") {
      field.checked = !!value;
    } else {
      field.value = value == null ? "" : String(value);
    }
  }

  function shapeValues() {
    return Array.prototype.map
      .call(document.querySelectorAll("[data-shape]"), function (box) {
        return box.checked ? box.value : null;
      })
      .filter(Boolean);
  }

  function setShapes(list) {
    var set = {};
    (list || []).forEach(function (name) {
      set[name] = true;
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-shape]"), function (box) {
      box.checked = !!set[box.value];
    });
  }

  function normalizeHex(value, fallback) {
    var text = String(value || "").trim();
    var fallbackHex = fallback || "#e06aa8";
    if (/^#[0-9a-fA-F]{6}$/.test(text)) return "#" + text.slice(1).toLowerCase();
    if (/^[0-9a-fA-F]{6}$/.test(text)) return "#" + text.toLowerCase();
    if (/^#[0-9a-fA-F]{3}$/.test(text)) {
      return (
        "#" +
        text
          .slice(1)
          .split("")
          .map(function (ch) {
            return ch + ch;
          })
          .join("")
          .toLowerCase()
      );
    }
    return fallbackHex;
  }

  function paletteColorsFromDom() {
    if (!paletteList) return lines(get("theme.colors").value);
    return Array.prototype.map.call(
      paletteList.querySelectorAll("[data-palette-color]"),
      function (input) {
        return normalizeHex(input.value, "#e06aa8");
      }
    );
  }

  function syncPaletteStore() {
    fillLines("theme.colors", paletteColorsFromDom());
    if (btnPaletteAdd) {
      btnPaletteAdd.disabled = paletteColorsFromDom().length >= PALETTE_MAX;
    }
    if (!suppressDirty) syncDirtyUi();
  }

  function renderPalette(colors) {
    if (!paletteList) return;
    var list = (colors && colors.length ? colors : ["#e06aa8", "#e2ac2b", "#49b7ef"]).slice(
      0,
      PALETTE_MAX
    );
    paletteList.replaceChildren();
    list.forEach(function (color, index) {
      var hex = normalizeHex(color, "#e06aa8");
      var row = document.createElement("div");
      row.className = "palette-row";

      var picker = document.createElement("input");
      picker.type = "color";
      picker.value = hex;
      picker.setAttribute("data-palette-color", "1");
      picker.setAttribute("aria-label", "Palette color " + (index + 1));

      var text = document.createElement("input");
      text.type = "text";
      text.className = "palette-hex";
      text.spellcheck = false;
      text.value = hex;
      text.setAttribute("aria-label", "Palette hex " + (index + 1));

      var remove = document.createElement("button");
      remove.type = "button";
      remove.className = "btn ghost tiny";
      remove.textContent = "Remove";
      remove.addEventListener("click", function () {
        row.remove();
        syncPaletteStore();
      });

      picker.addEventListener("input", function () {
        text.value = picker.value;
        syncPaletteStore();
      });
      text.addEventListener("change", function () {
        var next = normalizeHex(text.value, picker.value);
        picker.value = next;
        text.value = next;
        syncPaletteStore();
      });

      row.appendChild(picker);
      row.appendChild(text);
      row.appendChild(remove);
      paletteList.appendChild(row);
    });
    syncPaletteStore();
  }

  function syncColorPickers() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-color-for]"), function (picker) {
      var name = picker.getAttribute("data-color-for");
      var fallback = picker.getAttribute("data-color-fallback") || "#ffffff";
      var field = get(name);
      if (!field) return;
      picker.value = normalizeHex(field.value, fallback);
    });
  }

  function syncBrandColorLock() {
    var box = get("theme.useThemeColors");
    var locked = !!(box && box.checked);
    Array.prototype.forEach.call(document.querySelectorAll("[data-brand-color]"), function (label) {
      label.classList.toggle("is-locked", locked);
      Array.prototype.forEach.call(label.querySelectorAll("input"), function (input) {
        input.disabled = locked;
      });
    });
  }

  function bindColorPickers() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-color-for]"), function (picker) {
      if (picker.dataset.bound === "1") return;
      picker.dataset.bound = "1";
      var name = picker.getAttribute("data-color-for");
      var fallback = picker.getAttribute("data-color-fallback") || "#ffffff";
      var field = get(name);
      if (!field) return;

      picker.addEventListener("input", function () {
        setValue(name, picker.value);
        syncDirtyUi();
      });

      field.addEventListener("change", function () {
        var next = normalizeHex(field.value, fallback);
        field.value = next;
        picker.value = next;
        syncDirtyUi();
      });
    });
  }

  function applyConfig(cfg) {
    suppressDirty = true;
    setValue("channelName", cfg.channelName);
    setValue("channelMark", cfg.channelMark);
    fillLines("tagline", cfg.tagline);
    var themeEarly = cfg.theme || {};
    setValue("theme.useThemeColors", !!themeEarly.useThemeColors);
    setValue("theme.nameColor", themeEarly.nameColor || "#ffffff");
    setValue("theme.markColor", themeEarly.markColor || "#ffffff");
    setValue(
      "theme.sceneNameColor",
      themeEarly.sceneNameColor || themeEarly.lineColor || "#ffffff"
    );
    setValue("theme.taglineColor", themeEarly.taglineColor || "#ffffff");
    syncBrandColorLock();
    setValue("host", cfg.host || "127.0.0.1");
    setValue("twitchChannel", cfg.twitchChannel);
    setValue("youtubeChannelId", cfg.youtubeChannelId);
    setValue("youtubeApiKey", cfg.youtubeApiKey);
    var streamerBot = cfg.streamerBot || {};
    setValue("streamerBot.confirmed", !!streamerBot.confirmed);
    setValue("streamerBot.alertScene", streamerBot.alertScene || "Alerts Scene");
    setValue("streamerBot.alertSource", streamerBot.alertSource || "Alerts");
    setValue("ports.chat", cfg.ports.chat);
    setValue("ports.alerts", cfg.ports.alerts);
    setValue("ports.music", cfg.ports.music);
    fillLines("musicSources", cfg.musicSources);
    setValue("maxLines", cfg.maxLines);
    setValue("messageLife", cfg.messageLife);
    setValue("messageFade", cfg.messageFade);
    setValue("hideCommands", cfg.hideCommands);
    fillLines("hideNames", cfg.hideNames);
    setValue("chatEnabled", cfg.chatEnabled !== false);
    setValue("musicEnabled", cfg.musicEnabled !== false);
    setValue("alertsEnabled", cfg.alertsEnabled !== false);
    setValue("momentsEnabled", cfg.momentsEnabled !== false);
    var scenes = cfg.scenes || {};
    setValue("scenes.justChatting", scenes.justChatting !== false);
    setValue("scenes.brb", scenes.brb !== false);
    setValue("scenes.startingSoon", scenes.startingSoon !== false);
    setValue("scenes.streamEnding", scenes.streamEnding !== false);
    setValue("scenes.alertsScene", scenes.alertsScene !== false);
    var layoutChat = cfg.layoutChat || {};
    setValue("layoutChat.justChatting", layoutChat.justChatting !== false);
    setValue("layoutChat.brb", layoutChat.brb !== false);
    setValue("layoutChat.startingSoon", layoutChat.startingSoon !== false);
    setValue("layoutChat.streamEnding", layoutChat.streamEnding !== false);
    var layoutMusic = cfg.layoutMusic || {};
    setValue("layoutMusic.justChatting", layoutMusic.justChatting !== false);
    setValue("layoutMusic.brb", layoutMusic.brb !== false);
    setValue("layoutMusic.startingSoon", layoutMusic.startingSoon !== false);
    setValue("layoutMusic.streamEnding", layoutMusic.streamEnding !== false);
    var layoutGame = cfg.layoutGame || {};
    setValue("layoutGame.justChatting", layoutGame.justChatting !== false);

    var theme = cfg.theme || {};
    fillLines("theme.colors", theme.colors);
    renderPalette(theme.colors);
    setValue("theme.background", theme.background);
    setValue(
      "theme.backgroundOpacity",
      theme.backgroundOpacity == null ? 100 : theme.backgroundOpacity
    );
    syncColorPickers();
    setValue("theme.colorWheel", theme.colorWheel);
    setValue("theme.glow", theme.glow);
    setValue("theme.orbs", theme.orbs);
    setValue("theme.motes", theme.motes);
    setValue("theme.shapeCycle", theme.shapeCycle);
    setValue("theme.shapeSpin", theme.shapeSpin);
    setValue("theme.shapeExtrude", theme.shapeExtrude);
    setValue("theme.shapeTilt", theme.shapeTilt);
    setValue("theme.shapeBevel", theme.shapeBevel);
    setValue("theme.collision", theme.collision);
    setValue("theme.collisionClear", theme.collisionClear);
    setValue("theme.orbRandom", theme.orbRandom);
    setShapes(theme.shapes);
    setValue("theme.shapeShow", theme.shapeShow);
    setValue("theme.shapeWhere", theme.shapeWhere);
    setValue("theme.shapeCycleSeconds", theme.shapeCycleSeconds);
    setValue("theme.orbCount", theme.orbCount);
    setValue("theme.moteCount", theme.moteCount);
    setValue("theme.nowPlaying", theme.nowPlaying);

    var perks = cfg.perks || {};
    var titles = perks.titles || {};
    var perkLines = perks.lines || {};
    setValue("perks.enabled", perks.enabled !== false);
    setValue("perks.titles.bits", titles.bits || "");
    setValue("perks.titles.donations", titles.donations || "");
    setValue("perks.titles.gifts", titles.gifts || "");
    setValue("perks.titles.chat", titles.chat || "");
    setValue("perks.lines.bits", perkLines.bits || "");
    setValue("perks.lines.donations", perkLines.donations || "");
    setValue("perks.lines.gifts", perkLines.gifts || "");
    setValue("perks.lines.chat", perkLines.chat || "");

    var credits = cfg.credits || {};
    var cards = credits.cards || {};
    setValue("credits.enabled", credits.enabled !== false);
    [
      "totals",
      "bits",
      "donations",
      "gifts",
      "chat",
      "sound",
      "voice",
      "moments",
      "joined",
      "emoji",
    ].forEach(function (key) {
      var card = cards[key] || {};
      setValue("credits.cards." + key + ".enabled", card.enabled !== false);
      setValue("credits.cards." + key + ".title", card.title || "");
    });
    setValue("credits.thanks", credits.thanks || "");
    setValue("credits.soon", credits.soon || "");
    setValue("credits.empty", credits.empty || "");

    var alerts = cfg.alerts || {};
    var alertTitles = alerts.titles || {};
    setValue("alerts.x", alerts.x);
    setValue("alerts.y", alerts.y);
    setValue("alerts.width", alerts.width);
    setValue("alerts.height", alerts.height);
    setValue("alerts.holdMs", alerts.holdMs);
    setValue("alerts.enter", alerts.enter || "pop");
    setValue("alerts.exit", alerts.exit || "fade");
    setValue("alerts.enterMs", alerts.enterMs);
    setValue("alerts.exitMs", alerts.exitMs);
    setValue("alerts.fireworks", alerts.fireworks !== false);
    setValue(
      "alerts.fireworksOn",
      Array.isArray(alerts.fireworksOn) ? alerts.fireworksOn.join(", ") : ""
    );
    [
      "follow",
      "followYoutube",
      "sub",
      "resub",
      "member",
      "raid",
      "gift",
      "cheer",
      "superchat",
      "donation",
    ].forEach(function (key) {
      setValue("alerts.titles." + key, alertTitles[key] || "");
    });

    var rewardAlerts = cfg.rewardAlerts || {};
    var rewardTitles = rewardAlerts.titles || {};
    setValue("rewardAlerts.x", rewardAlerts.x);
    setValue("rewardAlerts.y", rewardAlerts.y);
    setValue("rewardAlerts.width", rewardAlerts.width);
    setValue("rewardAlerts.height", rewardAlerts.height);
    setValue("rewardAlerts.holdMs", rewardAlerts.holdMs);
    setValue("rewardAlerts.enter", rewardAlerts.enter || "drop");
    setValue("rewardAlerts.exit", rewardAlerts.exit || "fall");
    setValue(
      "rewardAlerts.enterMs",
      rewardAlerts.enterMs != null ? rewardAlerts.enterMs : rewardAlerts.dropMs
    );
    setValue(
      "rewardAlerts.exitMs",
      rewardAlerts.exitMs != null ? rewardAlerts.exitMs : rewardAlerts.fallMs
    );
    setValue("rewardAlerts.fireworks", rewardAlerts.fireworks !== false);
    setValue(
      "rewardAlerts.fireworksOn",
      Array.isArray(rewardAlerts.fireworksOn) ? rewardAlerts.fireworksOn.join(", ") : ""
    );
    setValue("rewardAlerts.awardPrefix", rewardAlerts.awardPrefix || "");
    setValue("rewardAlerts.awardPerkSuffix", rewardAlerts.awardPerkSuffix || "");
    ["bits", "donations", "gifts", "chat"].forEach(function (key) {
      setValue("rewardAlerts.titles." + key, rewardTitles[key] || "");
    });
    syncSceneDependents();
    syncPosHandles();
    refreshStreamerBotUi();
    suppressDirty = false;
    markClean();
  }

  function readConfig() {
    var ports = {
      chat: Number(get("ports.chat").value),
      alerts: Number(get("ports.alerts").value),
      music: Number(get("ports.music").value),
    };
    return {
      channelName: get("channelName").value,
      channelMark: get("channelMark").value,
      tagline: lines(get("tagline").value),
      host: get("host").value,
      twitchChannel: get("twitchChannel").value,
      youtubeChannelId: get("youtubeChannelId").value,
      youtubeApiKey: get("youtubeApiKey").value,
      streamerBot: {
        confirmed: get("streamerBot.confirmed").checked,
        alertScene: get("streamerBot.alertScene").value,
        alertSource: get("streamerBot.alertSource").value,
      },
      ports: ports,
      musicSources: lines(get("musicSources").value),
      maxLines: Number(get("maxLines").value),
      messageLife: Number(get("messageLife").value),
      messageFade: Number(get("messageFade").value),
      hideCommands: get("hideCommands").checked,
      hideNames: lines(get("hideNames").value),
      chatEnabled: get("chatEnabled").checked,
      musicEnabled: get("musicEnabled").checked,
      alertsEnabled: get("alertsEnabled").checked,
      momentsEnabled: get("momentsEnabled").checked,
      scenes: {
        justChatting: get("scenes.justChatting").checked,
        brb: get("scenes.brb").checked,
        startingSoon: get("scenes.startingSoon").checked,
        streamEnding: get("scenes.streamEnding").checked,
        alertsScene: get("scenes.alertsScene").checked,
      },
      layoutChat: {
        justChatting: get("layoutChat.justChatting").checked,
        brb: get("layoutChat.brb").checked,
        startingSoon: get("layoutChat.startingSoon").checked,
        streamEnding: get("layoutChat.streamEnding").checked,
      },
      layoutMusic: {
        justChatting: get("layoutMusic.justChatting").checked,
        brb: get("layoutMusic.brb").checked,
        startingSoon: get("layoutMusic.startingSoon").checked,
        streamEnding: get("layoutMusic.streamEnding").checked,
      },
      layoutGame: {
        justChatting: get("layoutGame.justChatting").checked,
      },
      theme: {
        colors: lines(get("theme.colors").value),
        background: get("theme.background").value,
        backgroundOpacity: Number(get("theme.backgroundOpacity").value),
        nameColor: get("theme.nameColor").value,
        markColor: get("theme.markColor").value,
        sceneNameColor: get("theme.sceneNameColor").value,
        taglineColor: get("theme.taglineColor").value,
        useThemeColors: get("theme.useThemeColors").checked,
        colorWheel: get("theme.colorWheel").checked,
        glow: get("theme.glow").checked,
        orbs: get("theme.orbs").checked,
        motes: get("theme.motes").checked,
        shapeCycle: get("theme.shapeCycle").checked,
        shapeSpin: get("theme.shapeSpin").checked,
        shapeExtrude: get("theme.shapeExtrude").checked,
        shapeTilt: get("theme.shapeTilt").checked,
        shapeBevel: get("theme.shapeBevel").checked,
        collision: get("theme.collision").checked,
        collisionClear: get("theme.collisionClear").checked,
        orbRandom: get("theme.orbRandom").checked,
        shapes: shapeValues(),
        shapeShow: get("theme.shapeShow").value,
        shapeWhere: get("theme.shapeWhere").value,
        shapeCycleSeconds: Number(get("theme.shapeCycleSeconds").value),
        orbCount: Number(get("theme.orbCount").value),
        moteCount: Number(get("theme.moteCount").value),
        nowPlaying: get("theme.nowPlaying").value,
      },
      perks: {
        enabled: get("perks.enabled").checked,
        titles: {
          bits: get("perks.titles.bits").value,
          donations: get("perks.titles.donations").value,
          gifts: get("perks.titles.gifts").value,
          chat: get("perks.titles.chat").value,
        },
        lines: {
          bits: get("perks.lines.bits").value,
          donations: get("perks.lines.donations").value,
          gifts: get("perks.lines.gifts").value,
          chat: get("perks.lines.chat").value,
        },
      },
      credits: {
        enabled: get("credits.enabled").checked,
        cards: {
          totals: {
            enabled: get("credits.cards.totals.enabled").checked,
            title: get("credits.cards.totals.title").value,
          },
          bits: {
            enabled: get("credits.cards.bits.enabled").checked,
            title: get("credits.cards.bits.title").value,
          },
          donations: {
            enabled: get("credits.cards.donations.enabled").checked,
            title: get("credits.cards.donations.title").value,
          },
          gifts: {
            enabled: get("credits.cards.gifts.enabled").checked,
            title: get("credits.cards.gifts.title").value,
          },
          chat: {
            enabled: get("credits.cards.chat.enabled").checked,
            title: get("credits.cards.chat.title").value,
          },
          sound: {
            enabled: get("credits.cards.sound.enabled").checked,
            title: get("credits.cards.sound.title").value,
          },
          voice: {
            enabled: get("credits.cards.voice.enabled").checked,
            title: get("credits.cards.voice.title").value,
          },
          moments: {
            enabled: get("credits.cards.moments.enabled").checked,
            title: get("credits.cards.moments.title").value,
          },
          joined: {
            enabled: get("credits.cards.joined.enabled").checked,
            title: get("credits.cards.joined.title").value,
          },
          emoji: {
            enabled: get("credits.cards.emoji.enabled").checked,
            title: get("credits.cards.emoji.title").value,
          },
        },
        thanks: get("credits.thanks").value,
        soon: get("credits.soon").value,
        empty: get("credits.empty").value,
      },
      alerts: {
        x: Number(get("alerts.x").value),
        y: Number(get("alerts.y").value),
        width: Number(get("alerts.width").value),
        height: Number(get("alerts.height").value),
        holdMs: Number(get("alerts.holdMs").value),
        enter: get("alerts.enter").value,
        exit: get("alerts.exit").value,
        enterMs: Number(get("alerts.enterMs").value),
        exitMs: Number(get("alerts.exitMs").value),
        fireworks: get("alerts.fireworks").checked,
        fireworksOn: String(get("alerts.fireworksOn").value || "")
          .split(",")
          .map(function (item) {
            return item.trim();
          })
          .filter(Boolean),
        titles: {
          follow: get("alerts.titles.follow").value,
          followYoutube: get("alerts.titles.followYoutube").value,
          sub: get("alerts.titles.sub").value,
          resub: get("alerts.titles.resub").value,
          member: get("alerts.titles.member").value,
          raid: get("alerts.titles.raid").value,
          gift: get("alerts.titles.gift").value,
          cheer: get("alerts.titles.cheer").value,
          superchat: get("alerts.titles.superchat").value,
          donation: get("alerts.titles.donation").value,
        },
      },
      rewardAlerts: {
        x: Number(get("rewardAlerts.x").value),
        y: Number(get("rewardAlerts.y").value),
        width: Number(get("rewardAlerts.width").value),
        height: Number(get("rewardAlerts.height").value),
        holdMs: Number(get("rewardAlerts.holdMs").value),
        enter: get("rewardAlerts.enter").value,
        exit: get("rewardAlerts.exit").value,
        enterMs: Number(get("rewardAlerts.enterMs").value),
        exitMs: Number(get("rewardAlerts.exitMs").value),
        dropMs: Number(get("rewardAlerts.enterMs").value),
        fallMs: Number(get("rewardAlerts.exitMs").value),
        fireworks: get("rewardAlerts.fireworks").checked,
        fireworksOn: String(get("rewardAlerts.fireworksOn").value || "")
          .split(",")
          .map(function (item) {
            return item.trim();
          })
          .filter(Boolean),
        awardPrefix: get("rewardAlerts.awardPrefix").value,
        awardPerkSuffix: get("rewardAlerts.awardPerkSuffix").value,
        titles: {
          bits: get("rewardAlerts.titles.bits").value,
          donations: get("rewardAlerts.titles.donations").value,
          gifts: get("rewardAlerts.titles.gifts").value,
          chat: get("rewardAlerts.titles.chat").value,
        },
      },
    };
  }

  function fitPreview() {
    var width = previewFrame.clientWidth || 1;
    var height = previewFrame.clientHeight || 1;
    previewScale = Math.min(width / CANVAS_W, height / CANVAS_H);
    previewStack.style.transform = "scale(" + previewScale + ")";
  }

  function numField(name, fallback) {
    var value = Number(get(name).value);
    return Number.isFinite(value) ? value : fallback;
  }

  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function alertBox() {
    var width = clamp(numField("alerts.width", 540), 120, CANVAS_W);
    var height = clamp(numField("alerts.height", 120), 40, CANVAS_H);
    var x = clamp(numField("alerts.x", 1010), 0, Math.max(0, CANVAS_W - width));
    var y = clamp(numField("alerts.y", 180), 0, Math.max(0, CANVAS_H - height));
    return { x: x, y: y, width: width, height: height };
  }

  function rewardBox() {
    var width = clamp(numField("rewardAlerts.width", 680), 200, CANVAS_W);
    var height = clamp(numField("rewardAlerts.height", 220), 80, CANVAS_H);
    var x = clamp(numField("rewardAlerts.x", 940), 0, Math.max(0, CANVAS_W - width));
    var y = clamp(numField("rewardAlerts.y", 420), 0, Math.max(0, CANVAS_H - height));
    return { x: x, y: y, width: width, height: height };
  }

  function placeHandle(handle, box) {
    if (!handle) return;
    handle.style.left = box.x + "px";
    handle.style.top = box.y + "px";
    handle.style.width = box.width + "px";
    handle.style.height = box.height + "px";
  }

  function postAlertPos(box) {
    if (!overlayAlert.contentWindow) return;
    overlayAlert.contentWindow.postMessage(
      {
        source: "qaulity-config",
        kind: "alerts-pos",
        x: box.x,
        y: box.y,
        width: box.width,
        height: box.height,
      },
      "*"
    );
  }

  function postRewardPos(box) {
    if (!overlayReward.contentWindow) return;
    overlayReward.contentWindow.postMessage(
      {
        source: "qaulity-config",
        kind: "reward-pos",
        x: box.x,
        y: box.y,
        width: box.width,
        height: box.height,
      },
      "*"
    );
  }

  function handlesVisible() {
    return !!(togHandles && togHandles.checked);
  }

  function streamerBotReady() {
    return !!(togSbReady && togSbReady.checked);
  }

  function alertPort() {
    var port = Number(get("ports.alerts").value);
    return Number.isFinite(port) && port > 0 ? port : 8766;
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      try {
        if (!document.execCommand("copy")) {
          reject(new Error("Copy failed"));
          return;
        }
        resolve();
      } catch (err) {
        reject(err);
      } finally {
        document.body.removeChild(area);
      }
    });
  }

  function renderStreamerBotUrls() {
    if (!sbUrlList) return;
    var port = alertPort();
    sbUrlList.innerHTML = "";
    SB_ALERT_EVENTS.forEach(function (item) {
      var row = document.createElement("div");
      row.className = "sb-url-row";
      var label = document.createElement("span");
      label.className = "sb-label";
      label.textContent = item.label;
      var field = document.createElement("input");
      field.type = "text";
      field.readOnly = true;
      field.value = item.path(port);
      field.setAttribute("aria-label", item.label + " URL");
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn tiny";
      btn.textContent = "Copy";
      btn.addEventListener("click", function () {
        copyText(field.value)
          .then(function () {
            setStatus("Copied " + item.label + " URL", "ok");
          })
          .catch(function () {
            setStatus("Could not copy URL", "err");
          });
      });
      row.appendChild(label);
      row.appendChild(field);
      row.appendChild(btn);
      sbUrlList.appendChild(row);
    });
  }

  function refreshStreamerBotUi() {
    if (alertsSbGate) alertsSbGate.hidden = streamerBotReady();
    syncPreviewOverlayLocks();
    renderStreamerBotUrls();
    syncOverlays(false);
  }

  function setPackStatus(text) {
    if (sbPackStatus) sbPackStatus.textContent = text || "";
  }

  async function fetchStreamerBotPack() {
    var data = await api("/api/streamerbot-pack", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(readConfig()),
    });
    if (!data || !data.importString) {
      throw new Error((data && data.error) || "Pack build failed");
    }
    return data;
  }

  function downloadTextFile(filename, text) {
    var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = filename || "quality-stream-kit-alerts.sb";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  async function downloadStreamerBotPack() {
    var pack = await fetchStreamerBotPack();
    downloadTextFile(pack.filename, pack.importString);
    var msg =
      "Downloaded " +
      pack.filename +
      " (" +
      pack.actionCount +
      " actions, delay " +
      pack.delayMs +
      " ms). Next: Import that file in Streamer.bot (group " +
      pack.group +
      "), then check Streamer.bot ready.";
    setPackStatus(msg);
    setStatus(msg, "ok");
  }

  async function copyStreamerBotPack() {
    var pack = await fetchStreamerBotPack();
    await copyText(pack.importString);
    var msg =
      "Copied import string (" +
      pack.actionCount +
      " actions). Next: Paste into Streamer.bot Import, then check Streamer.bot ready.";
    setPackStatus(msg);
    setStatus(msg, "ok");
  }

  function setObsActionStatus(text) {
    if (obsActionStatus) obsActionStatus.textContent = text || "";
  }

  function setExportStatus(text) {
    if (exportStatus) exportStatus.textContent = text || "";
  }

  function setLastExportPath(path) {
    lastExportPath = path || "";
    if (btnExportOpen) {
      btnExportOpen.disabled = !lastExportPath;
      btnExportOpen.title = lastExportPath
        ? "Open " + lastExportPath
        : "Open the last export folder in Explorer";
    }
  }

  async function loadExportDefaults() {
    var data = await api("/api/export");
    if (exportParent && !exportParent.value && data && data.defaultParent) {
      exportParent.placeholder = data.defaultParent;
    }
  }

  async function runExport(mode) {
    var label = mode === "backup" ? "Backup" : "Export kit";
    setExportStatus(label + "…");
    setStatus(label + "…", "busy");
    var body = {
      mode: mode,
      config: readConfig(),
    };
    var parent = exportParent && exportParent.value.trim();
    if (parent) body.destination = parent;
    var data = await api("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!data || !data.ok) {
      throw new Error((data && data.error) || label + " failed");
    }
    setLastExportPath(data.path || "");
    var warn = (data.warnings || []).join(" ");
    var msg =
      label +
      " written to " +
      data.path +
      (data.checklist ? " (" + data.checklist + ")" : "") +
      (warn ? " · " + warn : "");
    setExportStatus(msg);
    setStatus(msg, "ok");
    return data;
  }

  async function openExportFolder() {
    if (!lastExportPath) return;
    var data = await api("/api/export/open", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: lastExportPath }),
    });
    if (!data || !data.ok) {
      throw new Error((data && data.error) || "Could not open folder");
    }
    setExportStatus("Opened " + lastExportPath);
  }

  function readObsWebsocket() {
    return {
      host: obsWsHost ? obsWsHost.value : "127.0.0.1",
      port: obsWsPort ? Number(obsWsPort.value) : 4455,
      password: obsWsPassword ? obsWsPassword.value : "",
    };
  }

  function syncObsActionButtons(obsRunning) {
    var running = !!obsRunning;
    if (btnObsScenes) {
      btnObsScenes.disabled = !running;
      btnObsScenes.classList.toggle("btn-state-ok", running);
      btnObsScenes.classList.toggle("btn-state-blocked", !running);
      btnObsScenes.title = running
        ? "Create or update OBS scenes over WebSocket (OBS must stay open)."
        : "Open OBS first, then create scenes.";
    }
    if (btnObsScript) {
      btnObsScript.disabled = running;
      btnObsScript.classList.toggle("btn-state-ok", !running);
      btnObsScript.classList.toggle("btn-state-blocked", running);
      btnObsScript.title = running
        ? "Close OBS first. OBS overwrites the script list on quit."
        : "Register qaulity_obs.py while OBS is closed.";
    }
  }

  function applyDeployLocal(data, opts) {
    if (!data) return;
    opts = opts || {};
    var fillFields = opts.fillFields !== false;
    if (fillFields) {
      if (obsDestination && document.activeElement !== obsDestination) {
        obsDestination.value = data.destination || "";
      }
      var ws = data.obsWebsocket || {};
      if (obsWsHost && document.activeElement !== obsWsHost) {
        obsWsHost.value = ws.host || "127.0.0.1";
      }
      if (obsWsPort && document.activeElement !== obsWsPort) {
        obsWsPort.value = ws.port != null ? String(ws.port) : "4455";
      }
      if (obsWsPassword && ws.password != null && document.activeElement !== obsWsPassword) {
        obsWsPassword.value = ws.password;
      }
    }
    var bits = [];
    if (!data.exists) {
      bits.push(data.error || "Set a destination and save (creates deploy.local.json)");
    } else if (!data.destination) {
      bits.push("Set a deploy destination");
    } else if (!data.scriptReady) {
      bits.push("Run deploy so qaulity_obs.py exists at the destination");
    } else {
      bits.push("Deploy pack found");
    }
    bits.push(data.obsRunning ? "OBS is running" : "OBS is closed");
    if (obsStatusLine) obsStatusLine.textContent = bits.join(" · ");
    syncObsActionButtons(data.obsRunning);
  }

  function stopObsPoll() {
    if (obsPollTimer) {
      window.clearInterval(obsPollTimer);
      obsPollTimer = null;
    }
  }

  function startObsPoll() {
    stopObsPoll();
    obsPollTimer = window.setInterval(function () {
      loadDeployLocal({ fillFields: false }).catch(function () {
        return null;
      });
    }, 5000);
  }

  async function loadDeployLocal(opts) {
    var data = await api("/api/deploy-local");
    applyDeployLocal(data, opts);
    return data;
  }

  function readObsDestination() {
    return obsDestination ? String(obsDestination.value || "").trim() : "";
  }

  function requireObsDestination() {
    var destination = readObsDestination();
    if (!destination) {
      throw new Error("Set a deploy destination folder first (Browse or type a path).");
    }
    return destination;
  }

  async function browseObsDestination() {
    setObsActionStatus("Opening folder picker…");
    var data = await api("/api/browse-folder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ initial: readObsDestination() }),
    });
    if (data.cancelled || !data.path) {
      setObsActionStatus("Browse cancelled.");
      return;
    }
    if (obsDestination) obsDestination.value = data.path;
    setObsActionStatus("Selected " + data.path + ". Save or Run deploy next.");
    setStatus("Selected deploy destination", "ok");
  }

  async function saveObsWebsocket() {
    var destination = requireObsDestination();
    var data = await api("/api/deploy-local", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        destination: destination,
        obsWebsocket: readObsWebsocket(),
      }),
    });
    applyDeployLocal(data);
    setObsActionStatus("Saved destination and WebSocket settings to deploy.local.json");
    setStatus("Saved destination and WebSocket settings", "ok");
  }

  async function runObsDeploy() {
    var destination = requireObsDestination();
    setObsActionStatus("Deploying pack…");
    var data = await api("/api/deploy", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        destination: destination,
        obsWebsocket: readObsWebsocket(),
      }),
    });
    applyDeployLocal(data);
    var msg =
      "Deployed " +
      (data.copied != null ? data.copied + " files" : "pack") +
      " to " +
      (data.destination || destination) +
      (data.configCreated ? " (seeded config.json from example)" : "") +
      ".";
    setObsActionStatus(msg);
    setStatus(msg, "ok");
  }

  async function createObsScenes() {
    var destination = requireObsDestination();
    var ok = window.confirm(
      "Create / update scenes will add missing starter scenes to the current OBS collection.\n\n" +
        "Have you duplicated or exported your OBS scene collection?\n\n" +
        "Existing scenes with the same names are left alone (skipped)."
    );
    if (!ok) {
      setObsActionStatus("Create / update scenes cancelled.");
      return;
    }
    setObsActionStatus("Creating scenes…");
    var data = await api("/api/obs/scenes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        config: readConfig(),
        destination: destination,
        obsWebsocket: readObsWebsocket(),
        saveWebsocket: true,
      }),
    });
    var createdList = data.created || [];
    var skippedList = data.skipped || [];
    var created = createdList.join(", ") || "none";
    var skipped = skippedList.join(", ") || "none";
    var msg = "";
    if (data.deployed) {
      msg +=
        "Deployed pack" +
        (data.copied != null ? " (" + data.copied + " files)" : "") +
        ". ";
    }
    msg += "Scenes created: " + created + ". Skipped existing: " + skipped + ".";
    if (!createdList.length && skippedList.length) {
      msg +=
        " Nothing new was added. Rename or remove leftover scenes with those names, or use a fresh scene collection, then try again.";
    }
    setObsActionStatus(msg);
    setStatus(msg, createdList.length || data.deployed ? "ok" : "err");
    await loadDeployLocal();
  }

  async function registerObsScript() {
    var destination = requireObsDestination();
    var ok = window.confirm(
      "Create / update script edits the OBS scene collection while OBS is closed.\n\n" +
        "If the destination has no pack yet, it deploys first.\n\n" +
        "Have you duplicated or exported your OBS scene collection?\n\n" +
        "Close OBS before continuing."
    );
    if (!ok) {
      setObsActionStatus("Create / update script cancelled.");
      return;
    }
    setObsActionStatus("Updating script registration…");
    var data = await api("/api/obs/script", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        destination: destination,
        obsWebsocket: readObsWebsocket(),
        saveWebsocket: true,
      }),
    });
    var msg = "";
    if (data.deployed) {
      msg +=
        "Deployed pack" +
        (data.copied != null ? " (" + data.copied + " files)" : "") +
        ". ";
    }
    msg += data.changed
      ? "Script registered at " +
        data.scriptPath +
        ". Open OBS to load it."
      : "Script already registered at " + data.scriptPath + ". No change.";
    setObsActionStatus(msg);
    setStatus(msg, "ok");
    await loadDeployLocal();
  }

  function syncPosHandles() {
    var alert = alertBox();
    var reward = rewardBox();
    placeHandle(handleAlert, alert);
    placeHandle(handleReward, reward);
    handleAlert.hidden = !(
      togAlert.checked &&
      handlesVisible() &&
      alertsPreviewArmed()
    );
    handleReward.hidden = !(togReward.checked && handlesVisible() && rewardsPreviewArmed());
    if (togAlert.checked && alertsPreviewArmed()) postAlertPos(alert);
    if (togReward.checked && rewardsPreviewArmed()) postRewardPos(reward);
  }

  function canvasPoint(clientX, clientY) {
    var rect = previewStack.getBoundingClientRect();
    var scale = rect.width > 0 ? rect.width / CANVAS_W : previewScale || 1;
    return {
      x: (clientX - rect.left) / scale,
      y: (clientY - rect.top) / scale,
    };
  }

  function applyAlertBox(box) {
    get("alerts.x").value = String(box.x);
    get("alerts.y").value = String(box.y);
    get("alerts.width").value = String(box.width);
    get("alerts.height").value = String(box.height);
    placeHandle(handleAlert, box);
    postAlertPos(box);
  }

  function applyRewardBox(box) {
    get("rewardAlerts.x").value = String(box.x);
    get("rewardAlerts.y").value = String(box.y);
    get("rewardAlerts.width").value = String(box.width);
    get("rewardAlerts.height").value = String(box.height);
    placeHandle(handleReward, box);
    postRewardPos(box);
  }

  function bindHandleDrag(handle, kind) {
    if (!handle) return;
    var drag = null;

    handle.addEventListener("pointerdown", function (event) {
      if (event.button != null && event.button !== 0) return;
      if (event.target && event.target.closest && event.target.closest(".pos-resize")) return;
      event.preventDefault();
      var box = kind === "reward" ? rewardBox() : alertBox();
      var point = canvasPoint(event.clientX, event.clientY);
      drag = {
        mode: "move",
        offsetX: point.x - box.x,
        offsetY: point.y - box.y,
        x: box.x,
        y: box.y,
        width: box.width,
        height: box.height,
      };
      handle.classList.add("dragging");
      handle.setPointerCapture(event.pointerId);
    });

    handle.querySelectorAll(".pos-resize").forEach(function (grip) {
      grip.addEventListener("pointerdown", function (event) {
        if (event.button != null && event.button !== 0) return;
        event.preventDefault();
        event.stopPropagation();
        var box = kind === "reward" ? rewardBox() : alertBox();
        drag = {
          mode: "resize",
          edge: grip.getAttribute("data-resize") || "se",
          x: box.x,
          y: box.y,
          width: box.width,
          height: box.height,
        };
        handle.classList.add("dragging");
        handle.setPointerCapture(event.pointerId);
      });
    });

    handle.addEventListener("pointermove", function (event) {
      if (!drag) return;
      var point = canvasPoint(event.clientX, event.clientY);
      if (drag.mode === "resize") {
        if (kind === "reward") {
          var rewardWidth = Math.round(
            clamp(point.x - drag.x, 200, Math.max(200, CANVAS_W - drag.x))
          );
          var rewardHeight = Math.round(
            clamp(point.y - drag.y, 80, Math.max(80, CANVAS_H - drag.y))
          );
          if (drag.edge === "e") {
            rewardHeight = drag.height;
          }
          applyRewardBox({
            x: drag.x,
            y: drag.y,
            width: rewardWidth,
            height: rewardHeight,
          });
        } else {
          var alertWidth = Math.round(
            clamp(point.x - drag.x, 120, Math.max(120, CANVAS_W - drag.x))
          );
          var alertHeight = Math.round(
            clamp(point.y - drag.y, 40, Math.max(40, CANVAS_H - drag.y))
          );
          if (drag.edge === "e") {
            alertHeight = drag.height;
          }
          applyAlertBox({
            x: drag.x,
            y: drag.y,
            width: alertWidth,
            height: alertHeight,
          });
        }
        return;
      }
      var x = Math.round(clamp(point.x - drag.offsetX, 0, Math.max(0, CANVAS_W - drag.width)));
      var y = Math.round(clamp(point.y - drag.offsetY, 0, Math.max(0, CANVAS_H - drag.height)));
      if (kind === "reward") {
        applyRewardBox({ x: x, y: y, width: drag.width, height: drag.height });
      } else {
        applyAlertBox({ x: x, y: y, width: drag.width, height: drag.height });
      }
    });

    function endDrag(event) {
      if (!drag) return;
      var mode = drag.mode;
      drag = null;
      handle.classList.remove("dragging");
      try {
        handle.releasePointerCapture(event.pointerId);
      } catch (err) {
        /* already released */
      }
      var label = kind === "reward" ? "reward" : "alert";
      setStatus(
        mode === "resize" ? "Resized " + label : "Moved " + label + " position",
        "ok"
      );
    }

    handle.addEventListener("pointerup", endDrag);
    handle.addEventListener("pointercancel", endDrag);
  }

  function layoutIsCredits() {
    return layoutSelect.value === "credits";
  }

  function sceneMasterOn(key) {
    var field = get("scenes." + key);
    return field ? field.checked : true;
  }

  function setControlEnabled(input, on) {
    if (!input) return;
    input.disabled = !on;
    var label = input.closest(".check") || input.closest("label");
    if (label) label.classList.toggle("is-locked", !on);
  }

  function syncSceneDependents() {
    var chatOn = get("chatEnabled").checked;
    var musicOn = get("musicEnabled").checked;
    var alertsOn = get("alertsEnabled").checked;
    var creditsOn = get("credits.enabled").checked;
    var momentsOn = get("momentsEnabled").checked;
    var perksOn = get("perks.enabled").checked;
    form.querySelectorAll("[data-dep-scene]").forEach(function (input) {
      var sceneOn = sceneMasterOn(input.getAttribute("data-dep-scene"));
      var ok = sceneOn;
      if (input.hasAttribute("data-dep-chat")) ok = ok && chatOn;
      if (input.hasAttribute("data-dep-music")) ok = ok && musicOn;
      setControlEnabled(input, ok);
    });
    form.querySelectorAll("[data-dep-alerts]").forEach(function (input) {
      setControlEnabled(input, alertsOn);
    });
    form.querySelectorAll("[data-dep-credits]").forEach(function (input) {
      var ok = creditsOn;
      if (input.hasAttribute("data-dep-moments")) ok = ok && momentsOn;
      setControlEnabled(input, ok);
    });
    form.querySelectorAll("[data-dep-perks]").forEach(function (input) {
      setControlEnabled(input, perksOn);
    });
    syncPreviewLayoutOptions();
    syncPreviewOverlayLocks();
  }

  function syncPreviewLayoutOptions() {
    var map = {
      "just-chatting.html": "justChatting",
      "brb.html": "brb",
      "starting-soon.html": "startingSoon",
      "stream-ending.html": "streamEnding",
      credits: "streamEnding",
    };
    var firstVisible = null;
    Array.prototype.forEach.call(layoutSelect.options, function (opt) {
      var key = map[opt.value];
      var show = !key || sceneMasterOn(key);
      opt.hidden = !show;
      opt.disabled = !show;
      if (show && !firstVisible) firstVisible = opt.value;
    });
    var current = layoutSelect.options[layoutSelect.selectedIndex];
    if (current && (current.hidden || current.disabled) && firstVisible) {
      layoutSelect.value = firstVisible;
    }
  }

  function alertsFeatureOn() {
    var field = get("alertsEnabled");
    return field ? field.checked : true;
  }

  function perksFeatureOn() {
    var field = get("perks.enabled");
    return field ? field.checked : true;
  }

  function alertsPreviewArmed() {
    return alertsFeatureOn() && streamerBotReady();
  }

  function rewardsPreviewArmed() {
    return perksFeatureOn();
  }

  function syncPreviewOverlayLocks() {
    var chatOn = get("chatEnabled").checked;
    var musicOn = get("musicEnabled").checked;
    var credits = layoutIsCredits();
    if (!chatOn || credits) {
      if (!chatOn) togChat.checked = false;
      if (credits) togChat.checked = false;
      togChat.disabled = true;
      if (togChat.parentElement) {
        togChat.parentElement.classList.add("is-locked");
        togChat.parentElement.title = credits
          ? "Chat sits in the right column on scene layouts, not on Credits."
          : "Chat is disabled under Features.";
      }
    } else {
      togChat.disabled = false;
      if (togChat.parentElement) {
        togChat.parentElement.classList.remove("is-locked");
        togChat.parentElement.title =
          "Show the chat overlay in the right column (not used on Credits).";
      }
    }
    if (!musicOn) {
      togMusic.checked = false;
      togMusic.disabled = true;
      if (togMusic.parentElement) {
        togMusic.parentElement.classList.add("is-locked");
        togMusic.parentElement.title =
          "Now Playing is disabled under Features.";
      }
    } else {
      togMusic.disabled = false;
      if (togMusic.parentElement) {
        togMusic.parentElement.classList.remove("is-locked");
        togMusic.parentElement.title =
          "Show the Now Playing line over the layout (as when a music source is active).";
      }
    }

    var alertOk = alertsPreviewArmed();
    var alertReason = !alertsFeatureOn()
      ? "Stream alerts are disabled under Features."
      : SB_ALERT_DISABLED;
    if (!alertOk && togAlert.checked) togAlert.checked = false;
    togAlert.disabled = !alertOk;
    btnFireAlert.disabled = !alertOk;
    var alertLabel = togAlert.closest("label");
    var alertFire = btnFireAlert.closest(".fire-group");
    if (alertLabel) {
      alertLabel.classList.toggle("is-locked", !alertOk);
      alertLabel.title = alertOk
        ? "Arm the alert overlay. Stay quiet until you press Fire or Streamer.bot would trigger it."
        : alertReason;
    }
    if (alertFire) alertFire.classList.toggle("is-locked", !alertOk);
    btnFireAlert.title = alertOk
      ? "Play the next sample alert once using the current Enter/Exit settings."
      : alertReason;

    var rewardOk = rewardsPreviewArmed();
    var rewardReason = "Perks / reward alerts are disabled under Features.";
    if (!rewardOk && togReward.checked) togReward.checked = false;
    togReward.disabled = !rewardOk;
    btnFireReward.disabled = !rewardOk;
    var rewardLabel = togReward.closest("label");
    var rewardFire = btnFireReward.closest(".fire-group");
    if (rewardLabel) {
      rewardLabel.classList.toggle("is-locked", !rewardOk);
      rewardLabel.title = rewardOk
        ? "Arm the reward alert overlay. Stay quiet until you press Fire."
        : rewardReason;
    }
    if (rewardFire) rewardFire.classList.toggle("is-locked", !rewardOk);
    btnFireReward.title = rewardOk
      ? "Play the next sample reward alert once using the current Enter/Exit settings."
      : rewardReason;
  }

  function loadPreview() {
    var page = layoutSelect.value || "brb.html";
    if (page === "credits") {
      preview.src = "/endscreen.html?demo=1&preview=1&v=" + bust;
    } else {
      preview.src = "/layouts/" + page + "?preview=1&v=" + bust;
    }
    syncPreviewOverlayLocks();
    syncOverlays(true);
    fitPreview();
  }

  function setOverlay(frame, on, url) {
    if (!frame) return;
    if (on) {
      frame.hidden = false;
      if (frame.dataset.src !== url) {
        frame.dataset.src = url;
        frame.src = url;
      }
    } else {
      frame.hidden = true;
      frame.dataset.src = "";
      frame.removeAttribute("src");
    }
  }

  function armOverlay(frame, on, idleUrl, force) {
    if (!frame) return;
    if (!on) {
      setOverlay(frame, false, "");
      return;
    }
    frame.hidden = false;
    if (force || !frame.dataset.src) {
      frame.dataset.src = idleUrl;
      frame.src = idleUrl;
    }
  }

  function syncOverlays(force) {
    var stamp = force ? bust : Date.now();
    if (force) {
      overlayChat.dataset.src = "";
      overlayAlert.dataset.src = "";
      overlayReward.dataset.src = "";
      overlayMusic.dataset.src = "";
    }
    setOverlay(
      overlayChat,
      togChat.checked && !layoutIsCredits(),
      "/chat.html?demo=1&overlay=1&page=hold&v=" + stamp
    );
    armOverlay(
      overlayAlert,
      togAlert.checked && alertsPreviewArmed(),
      "/alert.html?overlay=1&v=" + bust,
      force
    );
    armOverlay(
      overlayReward,
      togReward.checked && rewardsPreviewArmed(),
      "/rewardalert.html?overlay=1&v=" + bust,
      force
    );
    setOverlay(
      overlayMusic,
      togMusic.checked,
      "/now-playing.html?demo=1&effect=" +
        encodeURIComponent(get("theme.nowPlaying").value || "letters") +
        "&v=" +
        stamp
    );
    syncPosHandles();
  }

  async function api(path, options) {
    var response = await fetch(path, options);
    var data = await response.json().catch(function () {
      return {};
    });
    if (!response.ok || data.ok === false) {
      throw new Error((data && data.error) || "Request failed (" + response.status + ")");
    }
    return data;
  }

  async function load() {
    setStatus("Loading…", "busy");
    var cfg = await api("/api/config");
    applyConfig(cfg);
    await loadExportDefaults().catch(function () {
      return null;
    });
    bust = Date.now();
    loadPreview();
    showSection(
      (document.querySelector(".sec.active") &&
        document.querySelector(".sec.active").getAttribute("data-sec")) ||
        "brand"
    );
    setStatus("Ready", "ok");
  }

  async function save() {
    setStatus("Saving…", "busy");
    syncPaletteStore();
    var data = await api("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(readConfig()),
    });
    applyConfig(data.config);
    bust = Date.now();
    loadPreview();
    setStatus("Saved config.json and refreshed config.js", "ok");
  }

  async function resetToExample() {
    if (!window.confirm("Replace config.json with the example defaults?")) {
      return;
    }
    setStatus("Resetting…", "busy");
    var data = await api("/api/reset", { method: "POST", body: "{}" });
    applyConfig(data.config);
    bust = Date.now();
    loadPreview();
    setStatus("Reset to example and saved", "ok");
  }

  var SECTION_MAP = {
    brand: ["brand"],
    look: ["look"],
    features: ["features"],
    scenes: ["scenes"],
    chat: ["chat"],
    alerts: ["alerts", "rewardAlerts"],
    ending: ["credits", "perks"],
    setup: ["connections", "ports", "pack", "obs", "streamerBot"],
  };

  function visibleFieldGroups() {
    return Array.prototype.slice.call(
      form.querySelectorAll(".block:not(.hidden) .field-group")
    );
  }

  function groupTitle(group) {
    var summary = group.querySelector(":scope > summary");
    if (!summary) return "Section";
    var titled = summary.querySelector(".field-group-title");
    var text = titled ? titled.textContent : summary.textContent;
    return String(text || "Section").replace(/\s+/g, " ").trim();
  }

  function slugTitle(text) {
    return String(text || "section")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 40);
  }

  function ensureGroupId(group, index) {
    if (group.id) return group.id;
    group.id = "fg-" + slugTitle(groupTitle(group)) + "-" + index;
    return group.id;
  }

  function openFieldGroup(target, exclusive) {
    if (!target) return;
    if (exclusive) {
      visibleFieldGroups().forEach(function (group) {
        if (group !== target) group.open = false;
      });
    }
    target.open = true;
  }

  function ensureTabGroups() {
    var groups = visibleFieldGroups();
    if (!groups.length) return;
    var solo = groups.length === 1;
    groups.forEach(function (group) {
      group.classList.toggle("solo-field-group", solo);
      if (solo) group.open = true;
    });
    if (solo) return;
    var anyOpen = groups.some(function (group) {
      return group.open;
    });
    if (!anyOpen) groups[0].open = true;
  }

  function rebuildSectionNav() {
    if (!sectionNav) return;
    sectionNav.replaceChildren();
    var groups = visibleFieldGroups();
    // One section: no jump pills; the group stays open as a plain panel.
    if (groups.length < 2) return;
    groups.forEach(function (group, index) {
      var title = groupTitle(group);
      ensureGroupId(group, index);
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "section-nav-item" + (group.open ? " active" : "");
      btn.textContent = title;
      btn.setAttribute("aria-controls", group.id);
      btn.addEventListener("click", function () {
        openFieldGroup(group, true);
        rebuildSectionNav();
        if (typeof group.scrollIntoView === "function") {
          group.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
      sectionNav.appendChild(btn);
    });
  }

  function snapshotConfig() {
    return JSON.stringify(readConfig());
  }

  var dirtyUiTimer = null;

  function syncDirtyUiNow() {
    var dirty = !suppressDirty && savedSnapshot !== "" && snapshotConfig() !== savedSnapshot;
    if (btnSave) {
      btnSave.disabled = !dirty;
      btnSave.title = dirty ? "Save changes to config.json" : "No unsaved changes";
    }
    if (btnReset) {
      btnReset.disabled = !dirty;
      btnReset.title = dirty
        ? "Replace config.json with the example defaults"
        : "No unsaved changes";
    }
    if (formDirtyHint) {
      formDirtyHint.textContent = dirty ? "Unsaved changes" : "";
    }
  }

  function syncDirtyUi() {
    if (dirtyUiTimer) window.clearTimeout(dirtyUiTimer);
    dirtyUiTimer = window.setTimeout(function () {
      dirtyUiTimer = null;
      syncDirtyUiNow();
    }, 120);
  }

  function markClean() {
    savedSnapshot = snapshotConfig();
    if (dirtyUiTimer) {
      window.clearTimeout(dirtyUiTimer);
      dirtyUiTimer = null;
    }
    syncDirtyUiNow();
  }

  function showSection(sec, opts) {
    var blocks = SECTION_MAP[sec] || [sec];
    var visible = {};
    blocks.forEach(function (id) {
      visible[id] = true;
    });
    document.querySelectorAll(".sec").forEach(function (item) {
      item.classList.toggle("active", item.getAttribute("data-sec") === sec);
    });
    document.querySelectorAll(".block").forEach(function (block) {
      var id = block.getAttribute("data-block");
      block.classList.toggle("hidden", !visible[id]);
    });
    form.classList.toggle("stack-blocks", blocks.length > 1);
    ensureTabGroups();
    var focusGroup = null;
    if (opts && opts.focusGroup) {
      focusGroup =
        typeof opts.focusGroup === "string"
          ? document.getElementById(opts.focusGroup) || form.querySelector(opts.focusGroup)
          : opts.focusGroup;
      if (focusGroup) openFieldGroup(focusGroup, true);
    }
    rebuildSectionNav();
    if (formScroll) formScroll.scrollTop = 0;
    if (focusGroup && typeof focusGroup.scrollIntoView === "function") {
      window.requestAnimationFrame(function () {
        focusGroup.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
    if (sec === "setup") {
      loadDeployLocal().catch(function () {
        return null;
      });
      startObsPoll();
    } else {
      stopObsPoll();
    }
  }

  form.addEventListener(
    "toggle",
    function (event) {
      var group = event.target;
      if (!group || !group.classList || !group.classList.contains("field-group")) {
        return;
      }
      var groups = visibleFieldGroups();
      if (groups.length < 2) {
        group.open = true;
        group.classList.add("solo-field-group");
        rebuildSectionNav();
        return;
      }
      if (group.open) {
        groups.forEach(function (other) {
          if (other !== group) other.open = false;
        });
      }
      rebuildSectionNav();
    },
    true
  );

  document.querySelectorAll(".sec").forEach(function (btn) {
    btn.addEventListener("click", function () {
      showSection(btn.getAttribute("data-sec"));
    });
  });

  if (btnScenesGotoObs) {
    btnScenesGotoObs.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      showSection("setup", { focusGroup: "fg-obs" });
    });
  }

  get("theme.useThemeColors").addEventListener("change", function () {
    syncBrandColorLock();
  });

  form.addEventListener("input", syncDirtyUi);
  form.addEventListener("change", syncDirtyUi);

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (btnSave && btnSave.disabled) return;
    save().catch(function (err) {
      setStatus(err.message || String(err), "err");
    });
  });

  if (btnSave) {
    btnSave.addEventListener("click", function () {
      if (btnSave.disabled) return;
      save().catch(function (err) {
        setStatus(err.message || String(err), "err");
      });
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", function () {
      if (btnReset.disabled) return;
      resetToExample().catch(function (err) {
        setStatus(err.message || String(err), "err");
      });
    });
  }

  document.getElementById("btn-refresh").addEventListener("click", function () {
    bust = Date.now();
    loadPreview();
    setStatus("Preview refreshed", "ok");
  });

  layoutSelect.addEventListener("change", loadPreview);

  function queryFrom(sample) {
    var query = new URLSearchParams();
    Object.keys(sample).forEach(function (key) {
      query.set(key, sample[key]);
    });
    query.set("overlay", "1");
    query.set("v", String(Date.now()));
    return query.toString();
  }

  function fireAlert() {
    if (!alertsFeatureOn()) {
      setStatus("Stream alerts are disabled under Features.", "err");
      return;
    }
    if (!streamerBotReady()) {
      setStatus(SB_ALERT_DISABLED, "err");
      return;
    }
    var sample = Object.assign({}, ALERT_SAMPLES[alertFireIndex % ALERT_SAMPLES.length], {
      enter: get("alerts.enter").value,
      exit: get("alerts.exit").value,
      enterMs: get("alerts.enterMs").value,
      holdMs: get("alerts.holdMs").value,
      exitMs: get("alerts.exitMs").value,
    });
    alertFireIndex += 1;
    var url = "/alert.html?" + queryFrom(sample);
    togAlert.checked = true;
    overlayAlert.hidden = false;
    overlayAlert.dataset.src = url;
    overlayAlert.src = url;
    syncPosHandles();
    setStatus("Fired alert: " + (sample.type || "alert"), "ok");
  }

  function fireReward() {
    if (!rewardsPreviewArmed()) {
      setStatus("Perks are disabled under Features. Reward alerts stay off.", "err");
      return;
    }
    var sample = Object.assign({}, REWARD_SAMPLES[rewardFireIndex % REWARD_SAMPLES.length], {
      enter: get("rewardAlerts.enter").value,
      exit: get("rewardAlerts.exit").value,
      enterMs: get("rewardAlerts.enterMs").value,
      holdMs: get("rewardAlerts.holdMs").value,
      exitMs: get("rewardAlerts.exitMs").value,
      dropMs: get("rewardAlerts.enterMs").value,
      fallMs: get("rewardAlerts.exitMs").value,
      perks: "1",
    });
    rewardFireIndex += 1;
    var url = "/rewardalert.html?" + queryFrom(sample);
    togReward.checked = true;
    overlayReward.hidden = false;
    overlayReward.dataset.src = url;
    overlayReward.src = url;
    syncPosHandles();
    setStatus("Fired reward: " + (sample.key || "reward"), "ok");
  }

  form.querySelectorAll("[data-master]").forEach(function (box) {
    box.addEventListener("change", function () {
      syncSceneDependents();
      syncOverlays(false);
      loadPreview();
    });
  });

  [togChat, togAlert, togReward, togMusic].forEach(function (box) {
    box.addEventListener("change", function () {
      syncOverlays(false);
    });
  });

  togHandles.addEventListener("change", function () {
    syncPosHandles();
  });

  btnFireAlert.addEventListener("click", fireAlert);
  btnFireReward.addEventListener("click", fireReward);

  togSbReady.addEventListener("change", function () {
    refreshStreamerBotUi();
    setStatus(
      streamerBotReady()
        ? "Streamer.bot marked ready. Alert Fire is unlocked."
        : "Streamer.bot not ready. Alert Fire is locked.",
      "ok"
    );
  });
  if (btnSbDownload) {
    btnSbDownload.addEventListener("click", function () {
      downloadStreamerBotPack().catch(function (err) {
        setPackStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnSbCopy) {
    btnSbCopy.addEventListener("click", function () {
      copyStreamerBotPack().catch(function (err) {
        setPackStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnExportKit) {
    btnExportKit.addEventListener("click", function () {
      runExport("kit").catch(function (err) {
        setExportStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnExportBackup) {
    btnExportBackup.addEventListener("click", function () {
      runExport("backup").catch(function (err) {
        setExportStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnExportOpen) {
    btnExportOpen.addEventListener("click", function () {
      openExportFolder().catch(function (err) {
        setExportStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnObsBrowse) {
    btnObsBrowse.addEventListener("click", function () {
      browseObsDestination().catch(function (err) {
        setObsActionStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnObsSaveWs) {
    btnObsSaveWs.addEventListener("click", function () {
      saveObsWebsocket().catch(function (err) {
        setObsActionStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnObsDeploy) {
    btnObsDeploy.addEventListener("click", function () {
      runObsDeploy().catch(function (err) {
        setObsActionStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnObsScenes) {
    btnObsScenes.addEventListener("click", function () {
      createObsScenes().catch(function (err) {
        setObsActionStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  if (btnObsScript) {
    btnObsScript.addEventListener("click", function () {
      registerObsScript().catch(function (err) {
        setObsActionStatus(err.message || String(err));
        setStatus(err.message || String(err), "err");
      });
    });
  }
  get("ports.alerts").addEventListener("input", renderStreamerBotUrls);
  get("ports.alerts").addEventListener("change", renderStreamerBotUrls);

  bindHandleDrag(handleAlert, "alert");
  bindHandleDrag(handleReward, "reward");

  overlayAlert.addEventListener("load", function () {
    if (togAlert.checked) postAlertPos(alertBox());
  });
  overlayReward.addEventListener("load", function () {
    if (togReward.checked) postRewardPos(rewardBox());
  });

  [
    "alerts.x",
    "alerts.y",
    "alerts.width",
    "alerts.height",
    "rewardAlerts.x",
    "rewardAlerts.y",
    "rewardAlerts.width",
    "rewardAlerts.height",
  ].forEach(function (name) {
    get(name).addEventListener("input", syncPosHandles);
    get(name).addEventListener("change", syncPosHandles);
  });

  if (btnPaletteAdd) {
    btnPaletteAdd.addEventListener("click", function () {
      var colors = paletteColorsFromDom();
      if (colors.length >= PALETTE_MAX) return;
      colors.push(colors[colors.length - 1] || "#e06aa8");
      renderPalette(colors);
    });
  }

  bindColorPickers();

  get("theme.nowPlaying").addEventListener("change", function () {
    if (togMusic.checked) syncOverlays(true);
  });

  window.addEventListener("resize", fitPreview);
  if (window.ResizeObserver) {
    new ResizeObserver(fitPreview).observe(previewFrame);
  }

  load().catch(function (err) {
    setStatus(err.message || String(err), "err");
  });
})();
