/* 智教学 · 背景粒子层
   轻量 canvas 星座粒子：低密度、低透明、鼠标轻微互动；
   支持 prefers-reduced-motion 与 ?static=1 静态模式。 */
(function () {
  const canvas = document.getElementById('bgCanvas');
  if (!canvas || !canvas.getContext) return;
  const ctx = canvas.getContext('2d');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const staticMode = new URLSearchParams(location.search).has('static');
  const TAU = Math.PI * 2;
  const palette = ['99,102,241', '6,182,212', '236,72,153', '139,92,246', '245,158,11'];
  let W = 0, H = 0, DPR = 1, parts = [], raf = 0, lastFrame = 0;
  let scrolling = false, scrollTimer = 0, busy = false;
  const mouse = { x: -9999, y: -9999, on: false };

  function build() {
    const count = Math.max(14, Math.min(36, Math.round((W * H) / 42000)));
    parts = Array.from({ length: count }, () => {
      const c = palette[(Math.random() * palette.length) | 0];
      return {
        x: Math.random() * W,
        y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.20,
        vy: (Math.random() - 0.5) * 0.20,
        r: 1.3 + Math.random() * 2.1,
        c,
        ph: Math.random() * TAU,
        sp: 0.0007 + Math.random() * 0.0011
      };
    });
  }

  function resize() {
    DPR = Math.min(window.devicePixelRatio || 1, 1.25);
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.round(W * DPR);
    canvas.height = Math.round(H * DPR);
    canvas.style.width = W + 'px';
    canvas.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    build();
    if (reduce || staticMode) draw(0);
  }

  function draw(t) {
    if (!W || !H) return;
    // 约 24fps 上限；滚动时完全停下，避免抢滚动帧
    if (!reduce && !staticMode) {
      if (scrolling) return;
      if (t - lastFrame < 41) { raf = requestAnimationFrame(draw); return; }
      lastFrame = t;
    }
    ctx.clearRect(0, 0, W, H);

    if (!reduce && !staticMode) {
      for (const p of parts) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < -20) p.x = W + 20;
        if (p.x > W + 20) p.x = -20;
        if (p.y < -20) p.y = H + 20;
        if (p.y > H + 20) p.y = -20;
        if (mouse.on) {
          const dx = p.x - mouse.x, dy = p.y - mouse.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 15000 && d2 > 1) {
            const f = 0.00022;
            p.vx += dx * f;
            p.vy += dy * f;
          }
        }
        p.vx = Math.max(-0.45, Math.min(0.45, p.vx * 0.995));
        p.vy = Math.max(-0.45, Math.min(0.45, p.vy * 0.995));
      }
    }

    // 粒子之间的细线
    for (let i = 0; i < parts.length; i++) {
      const a = parts[i];
      for (let j = i + 1; j < parts.length; j++) {
        const b = parts[j];
        const dx = a.x - b.x, dy = a.y - b.y;
        const d = Math.sqrt(dx * dx + dy * dy);
        if (d < 148) {
          const alpha = (1 - d / 148) * 0.32;
          ctx.strokeStyle = `rgba(${a.c},${alpha})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
    }

    // 鼠标连线
    if (mouse.on && !reduce && !staticMode) {
      for (const p of parts) {
        const dx = p.x - mouse.x, dy = p.y - mouse.y;
        const d = Math.sqrt(dx * dx + dy * dy);
        if (d < 180) {
          const alpha = (1 - d / 180) * 0.36;
          ctx.strokeStyle = `rgba(6,182,212,${alpha})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(mouse.x, mouse.y);
          ctx.stroke();
        }
      }
    }

    // 粒子本体 + 柔光
    for (const p of parts) {
      const tw = 0.55 + 0.35 * Math.sin((t || 0) * p.sp + p.ph);
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * 4.2, 0, TAU);
      ctx.fillStyle = `rgba(${p.c},${0.075 * tw})`;
      ctx.fill();

      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, TAU);
      ctx.fillStyle = `rgba(${p.c},${0.72 * tw})`;
      ctx.fill();
    }

    if (!reduce && !staticMode) raf = requestAnimationFrame(draw);
  }

  function stop() { if (raf) { cancelAnimationFrame(raf); raf = 0; } }
  function start() {
    if (reduce || staticMode) { draw(0); return; }
    if (busy) return;
    stop();
    raf = requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize, { passive: true });
  window.addEventListener('pointermove', (e) => {
    mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = true;
  }, { passive: true });
  window.addEventListener('pointerleave', () => { mouse.on = false; }, { passive: true });
  window.addEventListener('scroll', () => {
    scrolling = true;
    if (raf) { cancelAnimationFrame(raf); raf = 0; }
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => { scrolling = false; start(); }, 160);
  }, { passive: true });
  window.addEventListener('ai-busy', () => { busy = true; stop(); });
  window.addEventListener('ai-idle', () => { busy = false; start(); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stop(); else start();
  });

  resize();
  start();
})();
