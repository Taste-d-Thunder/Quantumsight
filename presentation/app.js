/* ==========================================================================
   QuantumSight — Keynote Choreography, Persistent Bloch Sphere & Interactivity
   ========================================================================== */

(() => {
  const slides = Array.from(document.querySelectorAll('.slide'));
  const totalSlides = slides.length;
  let current = 0;

  const progressBar = document.getElementById('top-progress');
  const hudDots = document.getElementById('hud-dots');
  const hudCounter = document.getElementById('hud-counter');
  const nebula = document.querySelector('.ambient-nebula');

  // ------------------------------------------------------------------------
  // 1. Persistent Bloch Sphere Wireframe + Quantum Wave Particles (Canvas)
  // ------------------------------------------------------------------------
  const canvas = document.getElementById('quantum-bg');
  const ctx = canvas.getContext('2d');
  let W = 0, H = 0, dpr = 1;

  // Per-slide target pose so the Bloch sphere glides smoothly during transitions
  const blochPoses = [
    { rx: 0.50, ry: 0.50, scale: 1.18, alpha: 0.34, tilt: 0.32, speed: 0.0055 }, // 1: Hero centerpiece
    { rx: 0.50, ry: 0.45, scale: 0.85, alpha: 0.22, tilt: 0.45, speed: 0.0040 }, // 2: Motivation bridge
    { rx: 0.84, ry: 0.24, scale: 0.58, alpha: 0.20, tilt: 0.28, speed: 0.0050 }, // 3: Architecture
    { rx: 0.78, ry: 0.48, scale: 0.92, alpha: 0.26, tilt: 0.55, speed: 0.0065 }, // 4: Quantum Circuits
    { rx: 0.88, ry: 0.80, scale: 0.68, alpha: 0.18, tilt: 0.38, speed: 0.0038 }, // 5: Benchmarks
    { rx: 0.14, ry: 0.80, scale: 0.72, alpha: 0.18, tilt: 0.48, speed: 0.0042 }, // 6: Feature Geometry
    { rx: 0.86, ry: 0.22, scale: 0.66, alpha: 0.20, tilt: 0.35, speed: 0.0048 }, // 7: Robustness & Telemetry
    { rx: 0.50, ry: 0.56, scale: 1.25, alpha: 0.30, tilt: 0.30, speed: 0.0060 }, // 8: Horizon
  ];

  const curPose = { ...blochPoses[0], rot: 0, wavePhase: 0 };

  const particles = Array.from({ length: 72 }, (_, i) => ({
    x: Math.random(),
    y: Math.random(),
    vx: (Math.random() - 0.5) * 0.00028,
    vy: (Math.random() - 0.5) * 0.00022,
    r: 1.1 + Math.random() * 2.0,
    phase: Math.random() * Math.PI * 2,
    hue: i % 3 === 0 ? 'violet' : 'cyan',
  }));

  function resizeCanvas() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth;
    H = window.innerHeight;
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener('resize', resizeCanvas);
  resizeCanvas();

  function project3D(x, y, z, cx, cy, R, rotY, tiltX) {
    // Rotate around Y
    const cosY = Math.cos(rotY), sinY = Math.sin(rotY);
    const x1 = x * cosY - z * sinY;
    const z1 = x * sinY + z * cosY;
    // Tilt around X
    const cosX = Math.cos(tiltX), sinX = Math.sin(tiltX);
    const y2 = y * cosX - z1 * sinX;
    const z2 = y * sinX + z1 * cosX;
    const persp = 3.2 / (3.2 - z2 * 0.55);
    return {
      px: cx + x1 * R * persp,
      py: cy + y2 * R * persp,
      z: z2,
    };
  }

  function drawBlochSphere(cx, cy, R, rot, tilt, alpha) {
    ctx.save();
    // Outer soft halo
    const grad = ctx.createRadialGradient(cx, cy, R * 0.15, cx, cy, R * 1.35);
    grad.addColorStop(0, `rgba(0, 240, 255, ${alpha * 0.28})`);
    grad.addColorStop(0.55, `rgba(139, 92, 246, ${alpha * 0.16})`);
    grad.addColorStop(1, 'rgba(5, 8, 20, 0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(cx, cy, R * 1.35, 0, Math.PI * 2);
    ctx.fill();

    // Latitude circles
    const lats = [-0.65, -0.32, 0, 0.32, 0.65];
    lats.forEach((lat, idx) => {
      const rLat = Math.sqrt(1 - lat * lat);
      ctx.beginPath();
      for (let s = 0; s <= 48; s++) {
        const a = (s / 48) * Math.PI * 2;
        const p = project3D(Math.cos(a) * rLat, lat, Math.sin(a) * rLat, cx, cy, R, rot, tilt);
        if (s === 0) ctx.moveTo(p.px, p.py);
        else ctx.lineTo(p.px, p.py);
      }
      ctx.strokeStyle = idx === 2
        ? `rgba(0, 240, 255, ${alpha * 0.85})`
        : `rgba(139, 92, 246, ${alpha * 0.42})`;
      ctx.lineWidth = idx === 2 ? 1.3 : 0.8;
      ctx.stroke();
    });

    // Longitude meridians
    for (let m = 0; m < 6; m++) {
      const phi = (m / 6) * Math.PI;
      ctx.beginPath();
      for (let s = 0; s <= 48; s++) {
        const theta = (s / 48) * Math.PI * 2;
        const x = Math.sin(theta) * Math.cos(phi);
        const y = Math.cos(theta);
        const z = Math.sin(theta) * Math.sin(phi);
        const p = project3D(x, y, z, cx, cy, R, rot, tilt);
        if (s === 0) ctx.moveTo(p.px, p.py);
        else ctx.lineTo(p.px, p.py);
      }
      ctx.strokeStyle = m % 2 === 0
        ? `rgba(0, 240, 255, ${alpha * 0.46})`
        : `rgba(139, 92, 246, ${alpha * 0.36})`;
      ctx.lineWidth = 0.85;
      ctx.stroke();
    }

    // Z-axis pole line (|0> to |1>)
    const north = project3D(0, -1.16, 0, cx, cy, R, rot, tilt);
    const south = project3D(0, 1.16, 0, cx, cy, R, rot, tilt);
    ctx.beginPath();
    ctx.moveTo(north.px, north.py);
    ctx.lineTo(south.px, south.py);
    ctx.strokeStyle = `rgba(248, 250, 252, ${alpha * 0.55})`;
    ctx.setLineDash([4, 4]);
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.setLineDash([]);

    // Precessing state vector |psi>
    const thetaVec = 0.68 + Math.sin(rot * 1.4) * 0.25;
    const phiVec = rot * 1.9;
    const vx = Math.sin(thetaVec) * Math.cos(phiVec);
    const vy = -Math.cos(thetaVec);
    const vz = Math.sin(thetaVec) * Math.sin(phiVec);
    const tip = project3D(vx, vy, vz, cx, cy, R, rot, tilt);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(tip.px, tip.py);
    ctx.strokeStyle = `rgba(0, 240, 255, ${Math.min(1, alpha * 2.2)})`;
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(tip.px, tip.py, 4.2, 0, Math.PI * 2);
    ctx.fillStyle = '#00F0FF';
    ctx.shadowColor = '#00F0FF';
    ctx.shadowBlur = 14;
    ctx.fill();
    ctx.restore();
  }

  function renderBg() {
    ctx.clearRect(0, 0, W, H);
    const target = blochPoses[current] || blochPoses[0];
    const lerp = 0.045;
    curPose.rx += (target.rx - curPose.rx) * lerp;
    curPose.ry += (target.ry - curPose.ry) * lerp;
    curPose.scale += (target.scale - curPose.scale) * lerp;
    curPose.alpha += (target.alpha - curPose.alpha) * lerp;
    curPose.tilt += (target.tilt - curPose.tilt) * lerp;
    curPose.speed += (target.speed - curPose.speed) * lerp;
    curPose.rot += curPose.speed;
    curPose.wavePhase += 0.014;

    // Subtle quantum wave ribbons at bottom
    ctx.save();
    for (let w = 0; w < 2; w++) {
      ctx.beginPath();
      const baseY = H * (0.83 + w * 0.045);
      for (let x = 0; x <= W; x += 18) {
        const y = baseY + Math.sin(x * 0.005 + curPose.wavePhase + w * 1.6) * (18 + w * 8);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = w === 0 ? 'rgba(0, 240, 255, 0.11)' : 'rgba(139, 92, 246, 0.10)';
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    ctx.restore();

    // Quantum wave particles + subtle entanglement links
    particles.forEach((p, idx) => {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0) p.x = 1;
      if (p.x > 1) p.x = 0;
      if (p.y < 0) p.y = 1;
      if (p.y > 1) p.y = 0;
      const px = p.x * W;
      const py = p.y * H;
      const twinkle = 0.25 + 0.35 * Math.sin(curPose.wavePhase * 1.8 + p.phase);
      ctx.beginPath();
      ctx.arc(px, py, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.hue === 'cyan'
        ? `rgba(0, 240, 255, ${twinkle})`
        : `rgba(139, 92, 246, ${twinkle})`;
      ctx.fill();

      // Connect nearby particles sparsely
      for (let j = idx + 1; j < Math.min(idx + 5, particles.length); j++) {
        const q = particles[j];
        const dx = (p.x - q.x) * W;
        const dy = (p.y - q.y) * H;
        const dist = Math.hypot(dx, dy);
        if (dist < 130) {
          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(q.x * W, q.y * H);
          ctx.strokeStyle = `rgba(0, 240, 255, ${(1 - dist / 130) * 0.08})`;
          ctx.lineWidth = 0.7;
          ctx.stroke();
        }
      }
    });

    const baseR = Math.min(W, H) * 0.24 * curPose.scale;
    drawBlochSphere(curPose.rx * W, curPose.ry * H, baseR, curPose.rot, curPose.tilt, curPose.alpha);
    requestAnimationFrame(renderBg);
  }
  requestAnimationFrame(renderBg);

  // ------------------------------------------------------------------------
  // 2. Slide Navigation & Choreography Triggers
  // ------------------------------------------------------------------------
  slides.forEach((_, i) => {
    const dot = document.createElement('button');
    dot.className = 'hud-dot' + (i === 0 ? ' active' : '');
    dot.title = `Slide ${i + 1}`;
    dot.addEventListener('click', () => goTo(i));
    hudDots.appendChild(dot);
  });

  function updateHUD() {
    const pct = ((current + 1) / totalSlides) * 100;
    progressBar.style.width = `${pct}%`;
    hudCounter.textContent = `${current + 1} / ${totalSlides}`;
    Array.from(hudDots.children).forEach((d, idx) => {
      d.classList.toggle('active', idx === current);
    });
    if (nebula) {
      const shiftX = (current - 3.5) * -1.4;
      nebula.style.transform = `translate3d(${shiftX}%, 0, 0)`;
    }
  }

  function runCountUps(slideEl) {
    const nums = slideEl.querySelectorAll('[data-countup]');
    nums.forEach((el) => {
      const target = parseFloat(el.dataset.countup);
      const decimals = parseInt(el.dataset.decimals || '2', 10);
      const prefix = el.dataset.prefix || '';
      const suffix = el.dataset.suffix || '';
      const duration = 950;
      const start = performance.now();
      function step(now) {
        const t = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - t, 3);
        const val = (target * eased).toFixed(decimals);
        el.textContent = `${prefix}${val}${suffix}`;
        if (t < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  function runBars(slideEl) {
    const bars = slideEl.querySelectorAll('.bar-fill[data-width]');
    bars.forEach((b) => { b.style.width = '0%'; });
    setTimeout(() => {
      bars.forEach((b, idx) => {
        setTimeout(() => {
          b.style.width = b.dataset.width;
        }, idx * 75);
      });
    }, 180);
  }

  // Slide 3: Sequential Glowing Signal Packet Animation
  let pipelineTimer = null;
  function triggerPipelinePulse() {
    const nodes = Array.from(document.querySelectorAll('#slide-3 .pipe-node'));
    const packet = document.getElementById('signal-packet');
    const pathEl = document.getElementById('pipeline-beam-path');
    if (!nodes.length || !packet || !pathEl) return;

    if (pipelineTimer) clearInterval(pipelineTimer);
    nodes.forEach((n) => n.classList.remove('is-lit'));

    const area = document.querySelector('#slide-3 .pipeline-stage-area');
    const svg = document.getElementById('pipeline-svg');
    const areaRect = area.getBoundingClientRect();
    svg.setAttribute('viewBox', `0 0 ${Math.max(1, areaRect.width)} ${Math.max(1, areaRect.height)}`);

    const hubs = Array.from(document.querySelectorAll('#slide-3 .pipe-visual-hub'));
    const centers = (hubs.length === nodes.length ? hubs : nodes).map((n) => {
      const r = n.getBoundingClientRect();
      return {
        x: r.left - areaRect.left + r.width / 2,
        y: r.top - areaRect.top + r.height / 2,
      };
    });
    const d = centers.map((c, idx) => `${idx === 0 ? 'M' : 'L'} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(' ');
    pathEl.setAttribute('d', d);
    const bgPath = document.getElementById('pipeline-beam-bg');
    if (bgPath) bgPath.setAttribute('d', d);

    let step = 0;
    function tick() {
      nodes.forEach((n, idx) => n.classList.toggle('is-lit', idx === step));
      const c = centers[step];
      packet.setAttribute('cx', c.x.toFixed(1));
      packet.setAttribute('cy', c.y.toFixed(1));
      packet.style.opacity = '1';
      step = (step + 1) % centers.length;
    }
    tick();
    pipelineTimer = setInterval(tick, 950);
  }

  // Slide 4: Gate-by-Gate Sequencer
  let gateTimer = null;
  function triggerGateSequence() {
    const chips = Array.from(document.querySelectorAll('#slide-4 .gate-chip'));
    if (!chips.length) return;
    if (gateTimer) clearInterval(gateTimer);
    let idx = 0;
    function tick() {
      chips.forEach((c, i) => c.classList.toggle('is-active-gate', i === idx));
      idx = (idx + 1) % chips.length;
    }
    tick();
    gateTimer = setInterval(tick, 1100);
  }

  function onEnterSlide(idx) {
    const slideEl = slides[idx];
    runCountUps(slideEl);
    runBars(slideEl);
    if (idx === 2) {
      setTimeout(triggerPipelinePulse, 360);
    } else if (pipelineTimer) {
      clearInterval(pipelineTimer);
      pipelineTimer = null;
    }
    if (idx === 3) {
      setTimeout(triggerGateSequence, 320);
    } else if (gateTimer) {
      clearInterval(gateTimer);
      gateTimer = null;
    }
  }

  function goTo(index, instant = false) {
    const next = Math.max(0, Math.min(totalSlides - 1, index));
    if (next === current && !instant) return;

    slides.forEach((s, idx) => {
      if (instant) s.style.transition = 'none';
      s.classList.remove('active', 'is-prev', 'is-next');
      if (idx === next) {
        s.classList.add('active');
      } else if (idx < next) {
        s.classList.add('is-prev');
      } else {
        s.classList.add('is-next');
      }
      if (instant) {
        void s.offsetWidth;
        s.style.transition = '';
      }
    });

    current = next;
    updateHUD();
    onEnterSlide(current);
  }

  document.getElementById('btn-prev').addEventListener('click', () => goTo(current - 1));
  document.getElementById('btn-next').addEventListener('click', () => goTo(current + 1));

  const btnReplay = document.getElementById('btn-replay-pulse');
  if (btnReplay) btnReplay.addEventListener('click', triggerPipelinePulse);

  // Overview grid & Lightbox
  const overview = document.getElementById('overview-modal');
  const lightbox = document.getElementById('lightbox');
  const lightboxImg = document.getElementById('lightbox-img');
  const lightboxCap = document.getElementById('lightbox-cap');

  function toggleOverview(force) {
    const next = typeof force === 'boolean' ? force : !overview.classList.contains('open');
    overview.classList.toggle('open', next);
    if (next) {
      document.querySelectorAll('.ov-tile').forEach((t, idx) => {
        t.classList.toggle('current', idx === current);
      });
    }
  }

  document.getElementById('btn-overview').addEventListener('click', () => toggleOverview());
  document.getElementById('btn-fullscreen').addEventListener('click', () => {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  });

  document.querySelectorAll('.ov-tile').forEach((tile) => {
    tile.addEventListener('click', () => {
      toggleOverview(false);
      goTo(parseInt(tile.dataset.slide, 10));
    });
  });

  document.querySelectorAll('.plot-frame').forEach((frame) => {
    frame.addEventListener('click', () => {
      const visibleImgs = Array.from(frame.querySelectorAll('img')).filter((img) => {
        const slot = img.closest('.plot-slot-hybrid, .plot-slot-classical');
        if (slot && getComputedStyle(slot).opacity === '0') return false;
        return getComputedStyle(img).display !== 'none';
      });
      const img = visibleImgs[0] || frame.querySelector('img');
      if (!img) return;
      lightboxImg.src = img.src;
      lightboxCap.textContent = img.alt || 'QuantumSight Experiment Plot';
      lightbox.classList.add('open');
    });
  });

  lightbox.addEventListener('click', () => lightbox.classList.remove('open'));

  window.addEventListener('keydown', (e) => {
    if (lightbox.classList.contains('open')) {
      if (e.key === 'Escape') lightbox.classList.remove('open');
      return;
    }
    if (e.key === 'g' || e.key === 'G') {
      toggleOverview();
      return;
    }
    if (e.key === 'Escape' && overview.classList.contains('open')) {
      toggleOverview(false);
      return;
    }
    if (e.key === 'f' || e.key === 'F') {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
      else document.exitFullscreen?.();
      return;
    }
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
      e.preventDefault();
      goTo(current + 1);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
      e.preventDefault();
      goTo(current - 1);
    } else if (/^[1-8]$/.test(e.key)) {
      goTo(parseInt(e.key, 10) - 1);
    }
  });

  // Touch swipe navigation
  let touchStartX = null;
  window.addEventListener('touchstart', (e) => { touchStartX = e.changedTouches[0].clientX; }, { passive: true });
  window.addEventListener('touchend', (e) => {
    if (touchStartX === null) return;
    const dx = e.changedTouches[0].clientX - touchStartX;
    if (Math.abs(dx) > 55) goTo(current + (dx < 0 ? 1 : -1));
    touchStartX = null;
  }, { passive: true });

  // ------------------------------------------------------------------------
  // 3. Slide 4: Circuit Encoding Switcher (4q Amplitude vs 2q Angle)
  // ------------------------------------------------------------------------
  const circuitTabs = document.querySelectorAll('[data-circuit-tab]');
  const circuitImg = document.getElementById('slide4-circuit-img');
  const circuitCap = document.getElementById('slide4-circuit-cap');
  circuitTabs.forEach((btn) => {
    btn.addEventListener('click', () => {
      circuitTabs.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const mode = btn.dataset.circuitTab;
      if (mode === '4q') {
        circuitImg.src = 'assets/mnist_4q/quantum_circuit.png';
        circuitCap.textContent = 'results/mnist_4q/quantum_circuit — 4 Qubits · AmplitudeEmbedding · 2 Layers';
      } else {
        circuitImg.src = 'assets/mnist_2q_angle/quantum_circuit.png';
        circuitCap.textContent = 'results/mnist_2q_angle/quantum_circuit.png — 2 Active Qubits · AngleEmbedding (RY)';
      }
    });
  });

  // ------------------------------------------------------------------------
  // 4. Slide 5: Benchmark Dataset Plot Switcher
  // ------------------------------------------------------------------------
  const s5Meta = {
    mnist_4q: 'MNIST (4q Amplitude · 50 ep) — Test Acc: 99.55% vs 98.26%',
    mnist_2q_angle: 'MNIST (2q Angle · 10 ep) — Test Acc: 96.32% vs 98.50%',
    cifar100_4q: 'CIFAR-100 (4q Amplitude · 50 ep) — Test Acc: 45.55% vs 33.34%',
    stl10_4q: 'STL-10 (4q Amplitude · 50 ep) — Test Acc: 74.44% vs 58.95%',
  };

  function selectS5Exp(exp) {
    document.querySelectorAll('[data-s5-exp]').forEach((el) => {
      el.classList.toggle('active', el.dataset.s5Exp === exp);
    });
    document.querySelectorAll('.bench-table tbody tr[data-exp]').forEach((tr) => {
      tr.classList.toggle('row-selected', tr.dataset.exp === exp);
    });
    document.getElementById('s5-test-img').src = `assets/${exp}/test_results.png`;
    document.getElementById('s5-curve-img').src = `assets/${exp}/training_curves_accuracy.png`;
    document.getElementById('s5-plot-label').textContent = s5Meta[exp] || exp;
  }

  document.querySelectorAll('[data-s5-exp]').forEach((btn) => {
    btn.addEventListener('click', () => selectS5Exp(btn.dataset.s5Exp));
  });
  document.querySelectorAll('.bench-table tbody tr[data-exp]').forEach((tr) => {
    tr.addEventListener('click', () => selectS5Exp(tr.dataset.exp));
  });

  // ------------------------------------------------------------------------
  // 5. Slide 6: Feature Geometry Triptych + Smooth Cross-Fade Toggle
  // ------------------------------------------------------------------------
  let s6Exp = 'mnist_4q';
  let s6View = 'split'; // 'split' | 'hybrid' | 'classical'
  let s6RightMetric = 'sep'; // 'sep' | 'cm'

  const s6Insights = {
    mnist_4q: 'MNIST 4q: Hybrid achieves Silhouette 0.913 (vs Classical 0.573) and LDA 0.996 with 76% PCA explained variance (vs 55%).',
    mnist_2q_angle: 'MNIST 2q Angle: 2-qubit RY manifold produces Silhouette 0.679 (vs Classical 0.550) along curved Hilbert arcs.',
    cifar100_4q: 'CIFAR-100 4q: 100 fine-grained classes remain dense in 2D PCA, yet Hybrid preserves +12.21% higher test separability.',
    stl10_4q: 'STL-10 4q: Hybrid yields cleaner high-resolution cluster cohesion (Silhouette 0.269) and +15.49% test accuracy gain.',
  };

  function updateSlide6() {
    document.getElementById('s6-pca-h').src = `assets/${s6Exp}/feature_space_pca_Hybrid.png`;
    document.getElementById('s6-pca-c').src = `assets/${s6Exp}/feature_space_pca_Classical.png`;
    document.getElementById('s6-tsne-h').src = `assets/${s6Exp}/feature_space_tsne_Hybrid.png`;
    document.getElementById('s6-tsne-c').src = `assets/${s6Exp}/feature_space_tsne_Classical.png`;

    const rightPrefix = s6RightMetric === 'sep' ? 'class_separation' : 'confusion_matrix';
    document.getElementById('s6-sep-h').src = `assets/${s6Exp}/${rightPrefix}_Hybrid.png`;
    document.getElementById('s6-sep-c').src = `assets/${s6Exp}/${rightPrefix}_Classical.png`;
    document.getElementById('s6-right-title').textContent = s6RightMetric === 'sep'
      ? 'Class Separation & RBF-SVM'
      : 'Test Confusion Matrix';
    document.getElementById('s6-insight-text').textContent = s6Insights[s6Exp];

    document.querySelectorAll('.dual-plot-stack').forEach((stack) => {
      stack.classList.remove('mode-fade', 'show-hybrid', 'show-classical');
      if (s6View !== 'split') {
        stack.classList.add('mode-fade', s6View === 'hybrid' ? 'show-hybrid' : 'show-classical');
      }
    });
  }

  document.querySelectorAll('[data-s6-exp]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-s6-exp]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      s6Exp = btn.dataset.s6Exp;
      updateSlide6();
    });
  });

  document.querySelectorAll('[data-s6-view]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-s6-view]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      s6View = btn.dataset.s6View;
      updateSlide6();
    });
  });

  document.querySelectorAll('[data-s6-right]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-s6-right]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      s6RightMetric = btn.dataset.s6Right;
      updateSlide6();
    });
  });

  // ------------------------------------------------------------------------
  // 6. Slide 7: Adversarial Robustness & Resource Telemetry Switcher
  // ------------------------------------------------------------------------
  const s7Notes = {
    mnist_2q_angle: {
      badge: 'MNIST 2q Angle · Ep 10',
      hybrid: '32.70%',
      classical: '11.06%',
      ratio: '2.96× Robust',
      telemetry: '2q Angle (10 ep): ~92s vs ~80s/ep · 4.2% avg CPU · ~12.2 GB RAM',
    },
    mnist_4q: {
      badge: 'MNIST 4q Amp · Peak Ep 45',
      hybrid: '45.27%',
      classical: '10.80%',
      ratio: '4.19× Robust',
      telemetry: '4q Amp (50 ep): 21.23s vs 108.44s/ep · 9.5% vs 23.2% CPU · ~4.5 GB RAM',
    },
    cifar100_4q: {
      badge: 'CIFAR-100 4q · 100 Classes',
      hybrid: '~1.20%',
      classical: '~0.95%',
      ratio: 'Fragile @ 100-cls',
      telemetry: 'CIFAR-100 (50 ep): ~180s vs ~520s/ep · 4.66 GB vs 4.76 GB RAM',
    },
    stl10_4q: {
      badge: 'STL-10 4q · 96×96 RGB',
      hybrid: '~6.60%',
      classical: '~6.40%',
      ratio: 'Comparable @ 96px',
      telemetry: 'STL-10 (50 ep): ~48s vs ~140s/ep · ~2.5–4.5 GB RAM',
    },
  };

  document.querySelectorAll('[data-s7-exp]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-s7-exp]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      const exp = btn.dataset.s7Exp;
      document.getElementById('s7-rob-img').src = `assets/${exp}/training_curves_robustness.png`;
      document.getElementById('s7-time-img').src = `assets/${exp}/resource_time.png`;
      document.getElementById('s7-cpu-img').src = `assets/${exp}/resource_cpu.png`;
      document.getElementById('s7-mem-img').src = `assets/${exp}/resource_memory.png`;

      const info = s7Notes[exp];
      if (info) {
        document.getElementById('s7-rob-badge').textContent = info.badge;
        document.getElementById('s7-rob-h').textContent = info.hybrid;
        document.getElementById('s7-rob-c').textContent = info.classical;
        document.getElementById('s7-rob-ratio').textContent = info.ratio;
        document.getElementById('s7-tel-note').textContent = info.telemetry;
      }
    });
  });

  // Initialize Slide 1 (or ?slide=N deep link)
  const params = new URLSearchParams(window.location.search);
  const startSlide = parseInt(params.get('slide') || '1', 10);
  if (!isNaN(startSlide) && startSlide >= 2 && startSlide <= totalSlides) {
    goTo(startSlide - 1, true);
  } else {
    updateHUD();
    onEnterSlide(0);
  }
})();
