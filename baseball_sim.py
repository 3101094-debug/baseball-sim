<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>3D 棒球打擊小遊戲</title>
  <style>
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; user-select: none; }
    html, body {
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: #0f172a;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans TC", sans-serif;
      color: #f8fafc;
    }
    #canvas-wrap {
      position: fixed;
      inset: 0;
      touch-action: none;
    }
    .hud-top {
      position: fixed;
      top: 12px;
      left: 12px;
      right: 12px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
      pointer-events: none;
      z-index: 10;
    }
    .panel {
      background: rgba(15, 23, 42, 0.78);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 12px;
      padding: 10px 12px;
      pointer-events: auto;
    }
    .score-box {
      display: flex;
      gap: 14px;
      font-size: 13px;
      font-weight: 600;
    }
    .score-box span strong {
      display: block;
      font-size: 18px;
      color: #fbbf24;
    }
    .cam-btns {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      max-width: 240px;
      justify-content: flex-end;
    }
    button {
      border: none;
      border-radius: 10px;
      padding: 8px 12px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      color: #f8fafc;
      background: rgba(51, 65, 85, 0.9);
      border: 1px solid rgba(255, 255, 255, 0.16);
    }
    button.active {
      background: #0284c7;
      border-color: #38bdf8;
    }
    .stats-toast {
      position: fixed;
      top: 86px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(251, 191, 36, 0.55);
      border-radius: 14px;
      padding: 10px 16px;
      text-align: center;
      z-index: 12;
      min-width: 260px;
      max-width: 92vw;
    }
    .stats-toast .verdict {
      font-size: 18px;
      font-weight: 800;
      color: #fde047;
      margin-bottom: 4px;
    }
    .stats-toast .metrics {
      font-size: 12px;
      color: #e2e8f0;
      display: flex;
      justify-content: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .controls-bottom {
      position: fixed;
      left: 12px;
      right: 12px;
      bottom: 14px;
      display: grid;
      grid-template-columns: 1fr 1.5fr 1fr;
      gap: 10px;
      z-index: 10;
    }
    .btn-pitch {
      background: #1d4ed8;
      font-size: 15px;
      padding: 14px 10px;
    }
    .btn-swing {
      background: #dc2626;
      border-color: #fca5a5;
      font-size: 18px;
      padding: 16px 12px;
      box-shadow: 0 8px 24px rgba(220, 38, 38, 0.4);
    }
    .btn-swing:active { transform: scale(0.97); }
    .btn-side {
      background: #334155;
      font-size: 14px;
      padding: 14px 10px;
    }
    .timing-bar {
      position: fixed;
      left: 50%;
      bottom: 84px;
      transform: translateX(-50%);
      width: min(320px, 84vw);
      height: 10px;
      border-radius: 999px;
      background: rgba(15, 23, 42, 0.85);
      border: 1px solid rgba(255, 255, 255, 0.25);
      overflow: hidden;
      z-index: 11;
    }
    .timing-zone {
      position: absolute;
      left: 68%;
      width: 20%;
      top: 0;
      bottom: 0;
      background: rgba(34, 197, 94, 0.55);
    }
    .timing-cursor {
      position: absolute;
      top: -2px;
      width: 8px;
      height: 14px;
      border-radius: 4px;
      background: #facc15;
      left: 0%;
    }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div class="hud-top">
    <div class="panel score-box">
      <span>全壘打<strong id="hud-hr">0</strong></span>
      <span>安打<strong id="hud-hit">0</strong></span>
      <span>打數<strong id="hud-ab">0</strong></span>
    </div>
    <div class="panel cam-btns">
      <button id="cam-batter" class="active" onclick="setCameraMode('batter')">打者第一人稱</button>
      <button id="cam-catcher" onclick="setCameraMode('catcher')">捕手視角</button>
      <button id="cam-broadcast" onclick="setCameraMode('broadcast')">轉播全景</button>
      <button id="cam-free" onclick="setCameraMode('free')">自由鏡頭</button>
    </div>
  </div>

  <div class="timing-bar">
    <div class="timing-zone"></div>
    <div class="timing-cursor" id="timing-cursor"></div>
  </div>

  <div class="stats-toast" id="stats-toast">
    <div class="verdict" id="stat-verdict">準備上場！按「投球」後抓準綠區揮棒</div>
    <div class="metrics">
      <span id="stat-ev">初速: --</span>
      <span id="stat-la">仰角: --</span>
      <span id="stat-dist">距離: --</span>
      <span id="stat-timing">時機: --</span>
    </div>
  </div>

  <div class="controls-bottom">
    <button class="btn-pitch" onclick="startPitch()">⚾ 投球</button>
    <button class="btn-swing" onclick="triggerSwing()">⚡ 揮棒</button>
    <button class="btn-side" id="btn-side" onclick="toggleBatterSide()">右打</button>
  </div>

  <script type="importmap">
    {
      "imports": {
        "three": "https://unpkg.com/three@0.169.0/build/three.module.js"
      }
    }
  </script>
  <script type="module">
    import * as THREE from 'three';

    const wrap = document.getElementById('canvas-wrap');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#7dd3fc');
    scene.fog = new THREE.Fog('#bae6fd', 120, 260);

    const camera = new THREE.PerspectiveCamera(56, window.innerWidth / window.innerHeight, 0.1, 450);
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    wrap.appendChild(renderer.domElement);

    // 光源
    scene.add(new THREE.HemisphereLight('#ffffff', '#334155', 1.1));
    const sun = new THREE.DirectionalLight('#fffbeb', 1.4);
    sun.position.set(45, 90, 55);
    sun.castShadow = true;
    scene.add(sun);

    // 透明防地底平面（僅在自由視角做邊界參考）
    const ground = new THREE.Mesh(
      new THREE.CircleGeometry(165, 48),
      new THREE.MeshStandardMaterial({ color: '#2f855a', roughness: 0.9 })
    );
    ground.receiveShadow = true;
    scene.add(ground);

    // 內野紅土
    const dirt = new THREE.Mesh(
      new THREE.RingGeometry(0.1, 30, 36, 1, -Math.PI / 4, Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: '#c68b59', roughness: 0.95, side: THREE.DoubleSide })
    );
    dirt.position.z = 0.03;
    scene.add(dirt);

    // 全壘打牆
    const wallPts = [];
    const wallHeight = 3.6;
    for (let i = 0; i <= 32; i++) {
      const ang = THREE.MathUtils.degToRad(-45 + (90 * i) / 32);
      const r = 104 + 16 * Math.cos(ang);
      wallPts.push(new THREE.Vector3(r * Math.sin(ang), r * Math.cos(ang), 0));
    }
    const wallShape = new THREE.BufferGeometry();
    const posArr = [];
    for (let i = 0; i < wallPts.length - 1; i++) {
      const a = wallPts[i], b = wallPts[i + 1];
      posArr.push(
        a.x, a.y, 0, b.x, b.y, 0, b.x, b.y, wallHeight,
        a.x, a.y, 0, b.x, b.y, wallHeight, a.x, b.y, wallHeight
      );
    }
    wallShape.setAttribute('position', new THREE.Float32BufferAttribute(posArr, 3));
    wallShape.computeVertexNormals();
    const wall = new THREE.Mesh(
      wallShape,
      new THREE.MeshStandardMaterial({ color: '#1e3a8a', side: THREE.DoubleSide })
    );
    scene.add(wall);

    // 精緻 3D 球員產生器（帽簷＋頭＋球衣＋手臂＋腿）
    function createPlayer(jerseyHex, capHex, facingYaw = 0, withGlove = true) {
      const g = new THREE.Group();
      const jerseyMat = new THREE.MeshStandardMaterial({ color: jerseyHex, roughness: 0.65 });
      const pantsMat = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.8 });
      const skinMat = new THREE.MeshStandardMaterial({ color: '#f1c27d', roughness: 0.7 });
      const capMat = new THREE.MeshStandardMaterial({ color: capHex, roughness: 0.5 });

      const legGeo = new THREE.CylinderGeometry(0.11, 0.09, 0.88, 10);
      legGeo.rotateX(Math.PI / 2);
      const leftLeg = new THREE.Mesh(legGeo, pantsMat);
      leftLeg.position.set(-0.2, 0, 0.44);
      const rightLeg = new THREE.Mesh(legGeo, pantsMat);
      rightLeg.position.set(0.2, 0, 0.44);

      const torsoGeo = new THREE.BoxGeometry(0.68, 0.36, 0.76);
      const torso = new THREE.Mesh(torsoGeo, jerseyMat);
      torso.position.set(0, 0, 1.24);
      torso.castShadow = true;

      const head = new THREE.Mesh(new THREE.SphereGeometry(0.23, 14, 14), skinMat);
      head.position.set(0, 0, 1.86);

      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.245, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.58), capMat);
      cap.position.set(0, 0, 1.89);

      const brim = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.24, 0.05), capMat);
      brim.position.set(0, 0.24, 1.88);

      const armGeo = new THREE.CylinderGeometry(0.07, 0.06, 0.62, 8);
      armGeo.rotateX(Math.PI / 2);
      const leftArm = new THREE.Mesh(armGeo, jerseyMat);
      leftArm.position.set(-0.45, 0.14, 1.34);
      leftArm.rotation.x = 0.45;
      const rightArm = new THREE.Mesh(armGeo, jerseyMat);
      rightArm.position.set(0.45, 0.14, 1.34);
      rightArm.rotation.x = 0.45;

      g.add(leftLeg, rightLeg, torso, head, cap, brim, leftArm, rightArm);

      if (withGlove) {
        const glove = new THREE.Mesh(
          new THREE.BoxGeometry(0.28, 0.28, 0.28),
          new THREE.MeshStandardMaterial({ color: '#78350f', roughness: 0.85 })
        );
        glove.position.set(-0.52, 0.42, 1.26);
        g.add(glove);
      }

      g.rotation.z = facingYaw;
      return g;
    }

    const batter = createPlayer('#dc2626', '#7f1d1d', 0, false);
    const pitcher = createPlayer('#1d4ed8', '#0f172a', Math.PI, true);
    pitcher.position.set(0, 18.44, 0.25);
    const catcher = createPlayer('#1e3a8a', '#0f172a', 0, true);
    catcher.position.set(0, -2.1, 0);

    const fielders = [
      [20.5, 23, Math.PI * 0.8],
      [11.5, 36, Math.PI],
      [-11.5, 36, Math.PI],
      [-20.5, 23, -Math.PI * 0.8],
      [-42, 74, Math.PI * 0.9],
      [0, 86, Math.PI],
      [42, 74, -Math.PI * 0.9],
    ].map(([x, y, yaw]) => {
      const p = createPlayer('#0d9488', '#134e4a', yaw, true);
      p.position.set(x, y, 0);
      return p;
    });

    // 球棒 Pivot
    const batPivot = new THREE.Group();
    const batMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.035, 0.055, 1.45, 10),
      new THREE.MeshStandardMaterial({ color: '#d4a373', roughness: 0.5 })
    );
    batMesh.rotation.x = Math.PI / 2;
    batMesh.position.set(0, 0.72, 0);
    batPivot.add(batMesh);
    scene.add(batter, pitcher, catcher, ...fielders, batPivot);

    // 棒球與軌跡
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.16, 14, 14),
      new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.3 })
    );
    scene.add(ball);

    const trailPts = [];
    const trailGeo = new THREE.BufferGeometry();
    const trailLine = new THREE.Line(trailGeo, new THREE.LineBasicMaterial({ color: '#facc15' }));
    scene.add(trailLine);

    // 遊戲狀態
    let isRightBatter = true;
    let cameraMode = 'batter';
    let phase = 'idle'; // idle | pitching | hit
    let pitchProgress = 0;
    let pitchSpeedKmh = 145;
    let swingActive = false;
    let swingTime = 0;
    let hasHitThisPitch = false;

    let ballPos = new THREE.Vector3(0, 18.44, 1.7);
    let ballVel = new THREE.Vector3(0, 0, 0);
    let stats = { hr: 0, hit: 0, ab: 0 };

    // 自由鏡頭觸控縮放與平移（受透明地板高度限制）
    let freeDist = 36, freeYaw = 0, freePitch = 0.35;
    let lastTouches = null, pinchStartDist = null;
    wrap.addEventListener('touchstart', (e) => {
      if (cameraMode !== 'free') return;
      if (e.touches.length === 1) {
        lastTouches = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      } else if (e.touches.length === 2) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        pinchStartDist = Math.hypot(dx, dy);
      }
    }, { passive: true });
    wrap.addEventListener('touchmove', (e) => {
      if (cameraMode !== 'free') return;
      if (e.touches.length === 1 && lastTouches) {
        const dx = e.touches[0].clientX - lastTouches.x;
        const dy = e.touches[0].clientY - lastTouches.y;
        freeYaw -= dx * 0.008;
        freePitch = THREE.MathUtils.clamp(freePitch + dy * 0.006, 0.05, 1.25);
        lastTouches = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      } else if (e.touches.length === 2 && pinchStartDist) {
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const dist = Math.hypot(dx, dy);
        freeDist = THREE.MathUtils.clamp(freeDist * (pinchStartDist / dist), 8, 120);
        pinchStartDist = dist;
      }
    }, { passive: true });

    function updateBatterPose() {
      const bx = isRightBatter ? -1.15 : 1.15;
      batter.position.set(bx, 0, 0);
      batPivot.position.set(bx * 0.85, 0.15, 1.22);
      batPivot.rotation.set(0, 0, isRightBatter ? 1.1 : -1.1);
      document.getElementById('btn-side').textContent = isRightBatter ? '右打' : '左打';
    }
    updateBatterPose();

    window.toggleBatterSide = () => {
      isRightBatter = !isRightBatter;
      updateBatterPose();
    };

    window.setCameraMode = (mode) => {
      cameraMode = mode;
      for (const id of ['batter', 'catcher', 'broadcast', 'free']) {
        document.getElementById('cam-' + id).classList.toggle('active', id === mode);
      }
    };

    window.startPitch = () => {
      phase = 'pitching';
      pitchProgress = 0;
      hasHitThisPitch = false;
      swingActive = false;
      pitchSpeedKmh = Math.round(132 + Math.random() * 28);
      trailPts.length = 0;
      document.getElementById('stat-verdict').textContent = `投手投出 ${pitchSpeedKmh} km/h，抓準綠區揮棒！`;
    };

    window.triggerSwing = () => {
      if (swingActive) return;
      swingActive = true;
      swingTime = 0;

      if (phase === 'pitching' && !hasHitThisPitch) {
        const diff = Math.abs(pitchProgress - 0.82);
        if (diff <= 0.22) {
          hasHitThisPitch = true;
          phase = 'hit';
          stats.ab += 1;

          const quality = 1 - diff / 0.22;
          const ev = 128 + quality * 48 + (Math.random() - 0.5) * 8;
          const la = THREE.MathUtils.clamp(16 + quality * 18 + (Math.random() - 0.5) * 14, 4, 48);
          const pullDir = (pitchProgress < 0.82 ? -1 : 1) * (isRightBatter ? 1 : -1);
          const sa = pullDir * (8 + Math.random() * 24);

          const speedMs = ev / 3.6;
          const laRad = THREE.MathUtils.degToRad(la);
          const saRad = THREE.MathUtils.degToRad(sa);
          ballVel.set(
            speedMs * Math.cos(laRad) * Math.sin(saRad),
            speedMs * Math.cos(laRad) * Math.cos(saRad),
            speedMs * Math.sin(laRad)
          );

          const timingLabel = pitchProgress < 0.72 ? '偏早' : pitchProgress > 0.92 ? '偏慢' : '準時';
          document.getElementById('stat-ev').textContent = `初速: ${ev.toFixed(1)} km/h`;
          document.getElementById('stat-la').textContent = `仰角: ${la.toFixed(1)}°`;
          document.getElementById('stat-timing').textContent = `時機: ${timingLabel}`;
        }
      }
    };

    function finishPlay(verdict, distMeters) {
      phase = 'idle';
      if (verdict.includes('全壘打')) stats.hr += 1;
      if (verdict.includes('安打') || verdict.includes('全壘打')) stats.hit += 1;
      document.getElementById('hud-hr').textContent = stats.hr;
      document.getElementById('hud-hit').textContent = stats.hit;
      document.getElementById('hud-ab').textContent = stats.ab;
      document.getElementById('stat-verdict').textContent = verdict;
      document.getElementById('stat-dist').textContent = `距離: ${distMeters.toFixed(1)} m`;
    }

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);

      // 時機條游標
      const cursorPct = phase === 'pitching' ? THREE.MathUtils.clamp(pitchProgress * 100, 0, 100) : 0;
      document.getElementById('timing-cursor').style.left = cursorPct + '%';

      if (phase === 'pitching') {
        pitchProgress += dt * (pitchSpeedKmh / 145) * 0.92;
        const t = Math.min(pitchProgress, 1);
        ballPos.set(
          THREE.MathUtils.lerp(0.15, 0, t),
          THREE.MathUtils.lerp(18.44, 0, t),
          THREE.MathUtils.lerp(1.82, 1.05, t)
        );
        if (pitchProgress >= 1 && !hasHitThisPitch) {
          stats.ab += 1;
          finishPlay('好球未揮棒 / 揮空', 0);
        }
      } else if (phase === 'hit') {
        ballVel.z -= 9.81 * dt;
        ballVel.multiplyScalar(1 - 0.08 * dt);
        ballPos.addScaledVector(ballVel, dt);
        const dist = Math.hypot(ballPos.x, ballPos.y);
        const angDeg = THREE.MathUtils.radToDeg(Math.atan2(ballPos.x, ballPos.y));
        if (dist >= 112 && ballPos.z >= wallHeight && Math.abs(angDeg) <= 45) {
          finishPlay('🚀 全壘打 (HR)！', dist);
        } else if (ballPos.z <= 0) {
          ballPos.z = 0;
          const verdict = Math.abs(angDeg) > 45 ? '❌ 界外球' : dist > 55 ? '⚾ 外野安打' : '內野滾地/接殺';
          finishPlay(verdict, dist);
        }
      }

      if (swingActive) {
        swingTime += dt * 4.5;
        const dir = isRightBatter ? 1 : -1;
        batPivot.rotation.z = (isRightBatter ? 1.1 : -1.1) - dir * Math.min(swingTime, 1) * 2.4;
        if (swingTime >= 1.2) swingActive = false;
      }

      ball.position.copy(ballPos);
      if (phase !== 'idle') {
        trailPts.push(ballPos.clone());
        if (trailPts.length > 90) trailPts.shift();
        trailGeo.setFromPoints(trailPts);
      }

      // 相機視角
      if (cameraMode === 'batter') {
        const bx = isRightBatter ? -0.95 : 0.95;
        camera.position.set(bx, -1.6, 1.72);
        camera.lookAt(0, 24, 1.25);
      } else if (cameraMode === 'catcher') {
        camera.position.set(0, -4.6, 1.55);
        camera.lookAt(0, 32, 1.2);
      } else if (cameraMode === 'broadcast') {
        camera.position.set(0, -28, 16);
        camera.lookAt(0, 46, 2);
      } else {
        const cx = freeDist * Math.cos(freePitch) * Math.sin(freeYaw);
        const cy = -freeDist * Math.cos(freePitch) * Math.cos(freeYaw);
        const cz = Math.max(1.2, freeDist * Math.sin(freePitch));
        camera.position.set(cx, cy + 25, cz);
        camera.lookAt(0, 28, 1);
      }

      renderer.render(scene, camera);
    }
    animate();

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  </script>
</body>
</html>
