(function () {
  const host = document.getElementById("shapes");
  if (!host) return;

  const previewLite = new URLSearchParams(location.search).get("preview") === "1";
  if (previewLite) document.documentElement.classList.add("preview-lite");

  const look = window.QAULITY_THEME || {
    shapes: ["circle", "square", "triangle"],
    shapeShow: "both",
    shapeCycle: true,
    shapeSpin: true,
    shapeWhere: "both",
    shapeCycleSeconds: 10,
    collision: true,
    collisionClear: true
  };
  if (previewLite) {
    look.collision = false;
    look.collisionClear = false;
    look.shapeExtrude = false;
    look.shapeBevel = false;
    look.shapeTilt = false;
  }
  const SVG_SHAPES = {
    triangle: true,
    diamond: true,
    pentagon: true,
    hexagon: true,
    star: true
  };
  const shapeNames = (look.shapes || []).slice();
  const forced = new URLSearchParams(location.search).get("shapes");
  host.dataset.show = look.shapeShow || "both";
  host.dataset.cycle = look.shapeCycle ? "rotate" : "still";
  host.dataset.spin = look.shapeSpin ? "on" : "off";
  host.dataset.collision = look.collision ? "on" : "off";
  host.dataset.clear = look.collisionClear ? "on" : "off";
  host.dataset.where = look.shapeWhere || "both";
  host.dataset.extrude = look.shapeExtrude ? "on" : "off";
  host.dataset.tilt = look.shapeTilt ? "on" : "off";
  host.dataset.bevel = look.shapeBevel ? "on" : "off";
  const floatHostEarly = document.getElementById("floaters");
  if (floatHostEarly) {
    floatHostEarly.dataset.extrude = host.dataset.extrude;
    floatHostEarly.dataset.tilt = host.dataset.tilt;
    floatHostEarly.dataset.bevel = host.dataset.bevel;
  }
  if (forced === "none" || !shapeNames.length) return;

  function buildModes() {
    if (look.shapeShow === "together") return ["mix"];
    const singles = shapeNames.slice();
    if (look.shapeShow === "individually") return singles;
    return singles.concat(["mix"]);
  }

  const modes = buildModes();
  let mode = 0;
  let locked = false;
  if (forced === "mix" || shapeNames.indexOf(forced) >= 0) {
    locked = true;
    const at = modes.indexOf(forced);
    if (at >= 0) mode = at;
    else {
      modes.splice(0, modes.length, forced);
      mode = 0;
    }
  }

  const floatHost = document.getElementById("floaters");
  if (!look.shapeSpin) {
    host.classList.add("no-spin");
    if (floatHost) floatHost.classList.add("no-spin");
  }
  const bodies = [];

  function regularPoints(sides, cx, cy, radius, startAngle) {
    const pts = [];
    for (let i = 0; i < sides; i += 1) {
      const angle = startAngle + (i * Math.PI * 2) / sides;
      pts.push(
        (cx + Math.cos(angle) * radius).toFixed(1) + "," +
        (cy + Math.sin(angle) * radius).toFixed(1)
      );
    }
    return pts.join(" ");
  }

  function starPoints(cx, cy, outer, inner, tips) {
    const pts = [];
    for (let i = 0; i < tips * 2; i += 1) {
      const radius = i % 2 === 0 ? outer : inner;
      const angle = -Math.PI / 2 + (i * Math.PI) / tips;
      pts.push(
        (cx + Math.cos(angle) * radius).toFixed(1) + "," +
        (cy + Math.sin(angle) * radius).toFixed(1)
      );
    }
    return pts.join(" ");
  }

  function pointsFor(kind, pointDown) {
    if (kind === "triangle") {
      return pointDown ? "6,8 94,8 50,96" : "50,4 96,94 4,94";
    }
    if (kind === "diamond") return "50,4 96,50 50,96 4,50";
    if (kind === "pentagon") return regularPoints(5, 50, 52, 44, -Math.PI / 2);
    if (kind === "hexagon") return regularPoints(6, 50, 50, 44, 0);
    if (kind === "star") return starPoints(50, 50, 46, 20, 5);
    return "";
  }

  function geo(kind, size, dur, reverse, lag, spinLag, pointDown) {
    const el = document.createElement("div");
    const polyShape = !!SVG_SHAPES[kind];
    el.className = "geo geo-" + kind + (polyShape ? " geo-poly" : "") + (reverse ? " reverse" : "");
    el.style.setProperty("--s", size + "px");
    el.style.setProperty("--dur", dur + "s");
    el.style.setProperty("--lag", lag);
    if (spinLag) el.style.setProperty("--spin-lag", spinLag);
    if (polyShape) {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", "0 0 100 100");
      const poly = document.createElementNS("http://www.w3.org/2000/svg", "polygon");
      poly.setAttribute("points", pointsFor(kind, pointDown));
      svg.appendChild(poly);
      el.appendChild(svg);
    }
    return el;
  }

  function center(kind, size, dur, reverse, lag, spinLag, pointDown) {
    const el = geo(kind, size, dur, reverse, lag, spinLag, pointDown);
    el.classList.add("geo-center");
    return el;
  }

  function reach() {
    const stage = document.querySelector(".stage");
    const chat = document.querySelector(".chat-column");
    const w = (floatHost && floatHost.clientWidth) || 2560;
    const h = (floatHost && floatHost.clientHeight) || 1440;
    let wall = null;
    if (stage && chat && !chat.hidden && stage.clientWidth) {
      const scale = stage.getBoundingClientRect().width / stage.clientWidth || 1;
      const sr = stage.getBoundingClientRect();
      const cr = chat.getBoundingClientRect();
      wall = {
        left: (cr.left - sr.left) / scale,
        top: (cr.top - sr.top) / scale,
        right: (cr.right - sr.left) / scale,
        bottom: (cr.bottom - sr.top) / scale
      };
    }
    return { w: w, h: h, wall: wall };
  }

  function radiusFor(size) {
    return size / 2;
  }

  function place(body, box) {
    const maxX = box.wall ? box.wall.left - body.r - 8 : box.w - body.r;
    const minX = body.r + 8;
    const minY = body.r + 8;
    const maxY = box.h - body.r - 8;
    let n = 0;
    while (n < 30) {
      body.x = minX + Math.random() * Math.max(1, maxX - minX);
      body.y = minY + Math.random() * Math.max(1, maxY - minY);
      const clear = bodies.every(function (other) {
        if (other === body || other.dying || !other.el.isConnected) return true;
        const dx = body.x - other.x;
        const dy = body.y - other.y;
        return dx * dx + dy * dy > (body.r + other.r + 24) * (body.r + other.r + 24);
      });
      if (clear) return;
      n += 1;
    }
  }

  function spawn(kind, size, dur, reverse, lag, x, y, vx, vy, cool) {
    const wrap = document.createElement("div");
    wrap.className = "geo-drift";
    wrap.appendChild(geo(kind, size, dur, reverse, lag, "", false));
    const body = {
      el: wrap,
      kind: kind,
      size: size,
      dur: dur,
      reverse: reverse,
      lag: lag,
      r: radiusFor(size),
      x: x,
      y: y,
      vx: vx,
      vy: vy,
      speed: Math.max(170, Math.hypot(vx, vy)),
      cool: cool || 0
    };
    bodies.push(body);
    wrap.style.left = x + "px";
    wrap.style.top = y + "px";
    return body;
  }

  function satellite(kind, size, dur, reverse, lag) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 180 + Math.random() * 120;
    const body = spawn(kind, size, dur, reverse, lag, 0, 0, Math.cos(angle) * speed, Math.sin(angle) * speed, 0);
    body.speed = speed;
    place(body, reach());
    body.el.style.left = body.x + "px";
    body.el.style.top = body.y + "px";
    return body.el;
  }

  const hits = [];

  function aliveCount() {
    return bodies.filter(function (body) { return body.el.isConnected; }).length;
  }

  function burst(body, ox, oy, tx, ty) {
    if (body.size < 22 || body.cool > 0 || body.dying || !body.el.isConnected) return;
    if (!look.collisionClear && aliveCount() >= 36) return;
    const parent = body.el.parentNode;
    const size = Math.max(16, Math.round(body.size * 0.62));
    [-1, 1].forEach(function (sign) {
      const child = spawn(
        body.kind,
        size,
        body.dur,
        body.reverse,
        body.lag,
        body.x + tx * sign * (size / 2 + 8) + ox * body.r * 0.3,
        body.y + ty * sign * (size / 2 + 8) + oy * body.r * 0.3,
        body.vx * 0.8 + tx * sign * 170 + ox * 50,
        body.vy * 0.8 + ty * sign * 170 + oy * 50,
        0.4
      );
      child.el.classList.add("born");
      if (parent) parent.appendChild(child.el);
    });
    body.el.remove();
  }

  function bouncePair(a, b) {
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dist = Math.hypot(dx, dy);
    const min = a.r + b.r;
    if (dist >= min || dist === 0) return;
    const nx = dx / dist;
    const ny = dy / dist;
    const overlap = min - dist;
    a.x -= nx * overlap / 2;
    a.y -= ny * overlap / 2;
    b.x += nx * overlap / 2;
    b.y += ny * overlap / 2;
    const vn = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
    if (vn > 0) {
      a.vx -= vn * nx;
      a.vy -= vn * ny;
      b.vx += vn * nx;
      b.vy += vn * ny;
      hits.push({ a: a, b: b, nx: nx, ny: ny });
    }
  }

  function bounceWall(body, wall) {
    const nearestX = Math.max(wall.left, Math.min(body.x, wall.right));
    const nearestY = Math.max(wall.top, Math.min(body.y, wall.bottom));
    let dx = body.x - nearestX;
    let dy = body.y - nearestY;
    const inside = dx === 0 && dy === 0;
    if (inside) {
      const toLeft = body.x - wall.left;
      const toRight = wall.right - body.x;
      const toTop = body.y - wall.top;
      const toBottom = wall.bottom - body.y;
      const min = Math.min(toLeft, toRight, toTop, toBottom);
      if (min === toLeft) {
        body.x = wall.left - body.r;
        body.vx = -Math.abs(body.vx);
      } else if (min === toRight) {
        body.x = wall.right + body.r;
        body.vx = Math.abs(body.vx);
      } else if (min === toTop) {
        body.y = wall.top - body.r;
        body.vy = -Math.abs(body.vy);
      } else {
        body.y = wall.bottom + body.r;
        body.vy = Math.abs(body.vy);
      }
      return;
    }
    const dist = Math.hypot(dx, dy);
    if (dist >= body.r) return;
    const nx = dx / dist;
    const ny = dy / dist;
    body.x += nx * (body.r - dist);
    body.y += ny * (body.r - dist);
    const vn = body.vx * nx + body.vy * ny;
    if (vn < 0) {
      body.vx -= 2 * vn * nx;
      body.vy -= 2 * vn * ny;
    }
  }

  function holdSpeed(body) {
    const speed = Math.hypot(body.vx, body.vy);
    if (speed > body.speed) {
      body.vx = body.vx / speed * body.speed;
      body.vy = body.vy / speed * body.speed;
    }
  }

  let last = 0;
  let recycleCool = 0;

  function retire(body) {
    if (body.dying) return;
    body.dying = true;
    body.el.classList.add("gone");
    window.setTimeout(function () {
      if (body.el.parentNode) body.el.parentNode.removeChild(body.el);
    }, 380);
  }

  function maybeRecycle() {
    const live = bodies.filter(function (body) { return body.el.isConnected && !body.dying; });
    if (live.length < 14) return;
    const crowded = live.length >= 20;
    if (recycleCool > 0 && !crowded) return;
    let small = live.filter(function (body) {
      return body.size < 96 && (body.cool <= 0 || crowded);
    });
    small.sort(function (a, b) { return a.size - b.size; });
    const drop = small.slice(0, Math.min(8, Math.max(0, live.length - 8)));
    if (drop.length < 3) return;
    drop.forEach(retire);
    if (recycleCool > 0) return;
    recycleCool = 0.8;
    const kind = modes[mode] === "mix"
      ? shapeNames[(Math.random() * shapeNames.length) | 0]
      : modes[mode];
    const angle = Math.random() * Math.PI * 2;
    const speed = 170 + Math.random() * 90;
    const body = spawn(kind, 112, 30, Math.random() > 0.5, "0s", 240, 240, Math.cos(angle) * speed, Math.sin(angle) * speed, 0.35);
    place(body, reach());
    body.el.style.left = body.x + "px";
    body.el.style.top = body.y + "px";
    body.el.classList.add("born");
    if (currentFloat) currentFloat.appendChild(body.el);
  }

  function tick(now) {
    const dt = Math.min(0.032, last ? (now - last) / 1000 : 0.016);
    last = now;
    const box = reach();
    if (recycleCool > 0) recycleCool -= dt;
    const active = bodies.filter(function (body) { return body.el.isConnected && !body.dying; });
    bodies.length = 0;
    active.forEach(function (body) { bodies.push(body); });
    function contain(body) {
      if (body.x < body.r) {
        body.x = body.r;
        body.vx = Math.abs(body.vx);
      } else if (body.x > box.w - body.r) {
        body.x = box.w - body.r;
        body.vx = -Math.abs(body.vx);
      }
      if (body.y < body.r) {
        body.y = body.r;
        body.vy = Math.abs(body.vy);
      } else if (body.y > box.h - body.r) {
        body.y = box.h - body.r;
        body.vy = -Math.abs(body.vy);
      }
      if (box.wall) bounceWall(body, box.wall);
    }
    active.forEach(function (body) {
      if (body.cool > 0) body.cool -= dt;
      body.x += body.vx * dt;
      body.y += body.vy * dt;
      contain(body);
    });
    if (look.collision) {
      hits.length = 0;
      for (let i = 0; i < active.length; i += 1) {
        for (let j = i + 1; j < active.length; j += 1) bouncePair(active[i], active[j]);
      }
      const seen = [];
      hits.forEach(function (hit) {
        const tx = -hit.ny;
        const ty = hit.nx;
        if (seen.indexOf(hit.a) < 0) {
          seen.push(hit.a);
          burst(hit.a, -hit.nx, -hit.ny, tx, ty);
        }
        if (seen.indexOf(hit.b) < 0) {
          seen.push(hit.b);
          burst(hit.b, hit.nx, hit.ny, tx, ty);
        }
      });
    }
    if (look.collision && look.collisionClear) maybeRecycle();
    bodies.forEach(function (body) {
      if (body.el.isConnected) contain(body);
    });
    bodies.forEach(function (body) {
      if (!body.el.isConnected) return;
      holdSpeed(body);
      body.el.style.left = body.x + "px";
      body.el.style.top = body.y + "px";
    });
    window.requestAnimationFrame(tick);
  }

  function fillCenters(set) {
    const kind = modes[mode];
    host.dataset.mode = kind;
    if (kind === "circle") {
      set.appendChild(center("circle", 900, 34, false, "0s"));
      set.appendChild(center("circle", 1140, 48, true, "-8s"));
    } else if (kind === "square") {
      set.appendChild(center("square", 820, 40, false, "0s"));
      set.appendChild(center("square", 1100, 56, true, "-8s", "-7s"));
    } else if (kind === "triangle") {
      set.appendChild(center("triangle", 960, 44, false, "-8s"));
      set.appendChild(center("triangle", 1180, 62, true, "0s", "", true));
    } else if (kind === "diamond") {
      set.appendChild(center("diamond", 900, 40, false, "0s"));
      set.appendChild(center("diamond", 1140, 54, true, "-8s"));
    } else if (kind === "pentagon") {
      set.appendChild(center("pentagon", 920, 42, false, "0s"));
      set.appendChild(center("pentagon", 1160, 56, true, "-8s"));
    } else if (kind === "hexagon") {
      set.appendChild(center("hexagon", 900, 40, false, "0s"));
      set.appendChild(center("hexagon", 1140, 54, true, "-8s"));
    } else if (kind === "star") {
      set.appendChild(center("star", 920, 44, false, "0s"));
      set.appendChild(center("star", 1160, 58, true, "-8s"));
    } else if (kind === "mix" && shapeNames.join() === "circle,square,triangle") {
      set.appendChild(center("circle", 1160, 50, true, "0s"));
      set.appendChild(center("square", 840, 36, false, "-8s", "-4.5s"));
      set.appendChild(center("triangle", 1000, 46, true, "-16s"));
    } else if (kind === "mix") {
      const sizes = [1160, 840, 1000, 900, 1040, 780, 1120];
      const durs = [50, 36, 46, 40, 54, 38, 48];
      shapeNames.forEach(function (name, i) {
        set.appendChild(center(
          name,
          sizes[i % sizes.length],
          durs[i % durs.length],
          i % 2 === 0,
          (-8 * i) + "s",
          i ? (-4 * i) + "s" : "",
          name === "triangle" && i % 2 === 1
        ));
      });
    }
  }

  function seedFloaters(floats) {
    const kind = modes[mode];
    let pool;
    if (kind !== "mix") pool = [kind, kind, kind, kind];
    else if (shapeNames.join() === "circle,square,triangle") pool = ["circle", "square", "triangle", "square"];
    else {
      pool = [];
      while (pool.length < 4) {
        for (let n = 0; n < shapeNames.length && pool.length < 4; n += 1) pool.push(shapeNames[n]);
      }
    }
    pool.forEach(function (shape, i) {
      const size = 78 + ((i * 37) % 70);
      floats.appendChild(satellite(shape, size, 22 + i * 4, i % 2 === 1, i % 2 ? "-16s" : "0s"));
    });
  }

  function kindFor(index) {
    const kind = modes[mode];
    if (kind === "mix") return shapeNames[index % shapeNames.length];
    return kind;
  }

  function retargetFloaters() {
    const live = bodies.filter(function (body) { return body.el.isConnected && !body.dying; });
    live.forEach(function (body, index) {
      const next = kindFor(index);
      const fresh = geo(next, body.size, body.dur, body.reverse, body.lag, "", false);
      const old = body.el.querySelector(".geo");
      if (old) body.el.replaceChild(fresh, old);
      else body.el.appendChild(fresh);
      body.kind = next;
      body.r = radiusFor(body.size);
    });
  }

  let current = null;
  let currentFloat = null;

  function showCenters() {
    const set = document.createElement("div");
    set.className = "shape-set";
    fillCenters(set);
    host.appendChild(set);
    current = set;
  }

  function show() {
    const where = look.shapeWhere || "both";
    host.dataset.mode = modes[mode];
    if (where !== "float") showCenters();
    if (where !== "center" && floatHost) {
      const floats = document.createElement("div");
      floats.className = "floater-set";
      seedFloaters(floats);
      floatHost.appendChild(floats);
      currentFloat = floats;
    }
  }

  function pulse() {
    const leaving = current;
    const leavingFloat = currentFloat;
    if (!leaving && !leavingFloat) return;
    if (leaving) leaving.classList.add("leaving");
    if (!leaving && leavingFloat) leavingFloat.classList.add("leaving");
    window.setTimeout(function () {
      if (leaving && leaving.parentNode) leaving.parentNode.removeChild(leaving);
      mode = (mode + 1) % modes.length;
      if ((look.shapeWhere || "both") !== "float") showCenters();
      if (!leaving && leavingFloat && floatHost) {
        if (leavingFloat.parentNode) leavingFloat.parentNode.removeChild(leavingFloat);
        const floats = document.createElement("div");
        floats.className = "floater-set";
        seedFloaters(floats);
        floatHost.appendChild(floats);
        currentFloat = floats;
      } else {
        retargetFloaters();
      }
    }, 800);
  }

  show();
  // Config GUI preview skips the physics loop; CSS handles center spin and that is enough.
  if (!previewLite && (look.shapeWhere || "both") !== "center") {
    window.requestAnimationFrame(tick);
  }
  if (!locked && look.shapeCycle && modes.length > 1) {
    window.setInterval(
      pulse,
      (look.shapeCycleSeconds || 10) * 1000 * (previewLite ? 2 : 1)
    );
  }
})();
