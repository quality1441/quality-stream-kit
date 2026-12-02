(function () {
  function rng(seed) {
    let s = seed % 2147483647;
    if (s <= 0) s += 2147483646;
    return function () {
      s = (s * 48271) % 2147483647;
      return s / 2147483647;
    };
  }

  const previewLite = new URLSearchParams(location.search).get("preview") === "1";
  if (previewLite) document.documentElement.classList.add("preview-lite");

  const look = window.QAULITY_THEME || {
    colors: ["#e06aa8", "#e2ac2b", "#49b7ef"],
    orbs: true,
    orbCount: 9,
    orbRandom: false,
    motes: true,
    moteCount: 22
  };
  const colors = look.colors && look.colors.length ? look.colors : ["#e06aa8", "#e2ac2b", "#49b7ef"];
  const motes = document.getElementById("motes");
  const orbs = document.getElementById("orbs");
  const classic = colors.length === 3 && colors[0] === "#e06aa8" && colors[1] === "#e2ac2b" && colors[2] === "#49b7ef";
  const moteCount = previewLite
    ? Math.min(look.motes ? look.moteCount : 0, 6)
    : look.motes
      ? look.moteCount
      : 0;
  const orbCount = previewLite
    ? Math.min(look.orbs ? look.orbCount : 0, 3)
    : look.orbs
      ? look.orbCount
      : 0;

  if (motes) {
    motes.dataset.count = String(moteCount);
    if (moteCount > 0) {
      const moteRand = rng(11);
      for (let n = 0; n < moteCount; n += 1) {
        const el = document.createElement("i");
        const size = 4 + moteRand() * 8;
        const color = colors[(moteRand() * colors.length) | 0];
        el.style.width = size + "px";
        el.style.height = size + "px";
        el.style.left = (moteRand() * 74 + 3) + "%";
        el.style.top = (moteRand() * 82 + 6) + "%";
        el.style.setProperty("--dx", Math.round(moteRand() * 220 - 110) + "px");
        el.style.setProperty("--dy", Math.round(moteRand() * 200 - 100) + "px");
        el.style.background = color;
        el.style.animationDuration = (14 + moteRand() * 16) + "s";
        el.style.animationDelay = (-moteRand() * 18) + "s";
        motes.appendChild(el);
      }
    }
  }

  const spots = [
    ["gold", 2, 76, 180, 70, "#e2ac2b"],
    ["teal", 24, 84, 140, -80, "#49b7ef"],
    ["rose", 48, 78, -160, 90, "#e06aa8"],
    ["gold", 68, 82, -120, 60, "#e2ac2b"],
    ["teal", -4, 6, 200, 160, "#49b7ef"],
    ["rose", 72, 4, -140, 180, "#e06aa8"],
    ["gold", 34, -2, 80, 150, "#e2ac2b"],
    ["teal", 6, 36, 220, -100, "#49b7ef"],
    ["rose", 58, 90, -90, -50, "#e06aa8"]
  ];

  if (orbs) {
    const count = orbCount;
    orbs.dataset.count = String(count);
    orbs.dataset.random = look.orbRandom ? "on" : "off";
    if (count > 0) {
      const orbRand = rng(71);
      const stock = !previewLite && classic && !look.orbRandom && count === 9;
      for (let n = 0; n < count; n += 1) {
        const el = document.createElement("i");
        const size = (previewLite ? 180 : 340) + orbRand() * (previewLite ? 100 : 220);
        el.style.width = size + "px";
        el.style.height = size + "px";
        if (stock) {
          const spot = spots[n];
          el.className = spot[0];
          el.style.left = spot[1] + "%";
          el.style.top = spot[2] + "%";
          el.style.setProperty("--dx", spot[3] + "px");
          el.style.setProperty("--dy", spot[4] + "px");
          el.style.setProperty("--c", spot[5]);
          el.style.setProperty("--fade", spot[0] === "gold" ? "0s" : spot[0] === "teal" ? "-16s" : "-8s");
        } else if (look.orbRandom) {
          const color = colors[n % colors.length];
          el.style.left = (orbRand() * 78) + "%";
          el.style.top = (orbRand() * 84) + "%";
          el.style.setProperty("--dx", Math.round(orbRand() * 380 - 190) + "px");
          el.style.setProperty("--dy", Math.round(orbRand() * 320 - 160) + "px");
          el.style.setProperty("--c", color);
          el.style.setProperty("--fade", (-n * 4) + "s");
        } else {
          const spot = spots[n % spots.length];
          const shift = Math.floor(n / spots.length) * 7;
          const color = colors[n % colors.length];
          el.style.left = (spot[1] + shift) + "%";
          el.style.top = (spot[2] + shift) + "%";
          el.style.setProperty("--dx", spot[3] + "px");
          el.style.setProperty("--dy", spot[4] + "px");
          el.style.setProperty("--c", color);
          el.style.setProperty("--fade", (-n * 3) + "s");
        }
        el.style.setProperty("--lag", (-orbRand() * 12) + "s");
        orbs.appendChild(el);
      }
    }
  }
})();
