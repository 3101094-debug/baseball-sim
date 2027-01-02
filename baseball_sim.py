<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>3D 捕手配球模擬遊戲</title>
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
      background: rgba(15, 23, 42, 0.82);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 12px;
      padding: 10px 12px;
      pointer-events: auto;
    }
    .count-box {
      display: flex;
      gap: 12px;
      font-size: 12px;
      font-weight: 700;
    }
    .count-box span strong {
      display: block;
      font-size: 17px;
      color: #38bdf8;
    }
    .cam-btns {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      max-width: 245px;
      justify-content: flex-end;
    }
    button {
      border: none;
      border-radius: 10px;
      padding: 8px 11px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      color: #f8fafc;
      background: rgba(51, 65, 85, 0.92);
      border: 1px solid rgba(255, 255, 255, 0.16);
    }
    button.active {
      background: #0284c7;
      border-color: #7dd3fc;
    }
    .zone-overlay {
      position: fixed;
      left: 50%;
      top: 46%;
      transform: translate(-50%, -50%);
      width: 196px;
      height: 196px;
      border: 2px solid rgba(255, 255, 255, 0.55);
      border-radius: 10px;
      background: rgba(15, 23, 42, 0.14);
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      grid-template-rows: repeat(3, 1fr);
      gap: 2px;
      padding: 4px;
      z-index: 11;
    }
    .zone-overlay.hidden { display: none; }
    .zone-cell {
      border: 1px dashed rgba(255, 255, 255, 0.35);
      border-radius: 6px;
      background: rgba(255, 255, 255, 0.04);
      color: #e2e8f0;
      font-size: 11px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0;
    }
    .zone-cell.selected {
      background: rgba(34, 197, 94, 0.45);
      border: 2px solid #4ade80;
      color: #ffffff;
    }
    .toast {
      position: fixed;
      top: 84px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(56, 189, 248, 0.55);
      border-radius: 12px;
      padding: 8px 14px;
      text-align: center;
      z-index: 12;
      min-width: 260px;
      max-width: 92vw;
    }
    .toast .verdict {
      font-size: 16px;
      font-weight: 800;
      color: #fde047;
    }
    .toast .sub {
      font-size: 12px;
      color: #cbd5e1;
      margin-top: 2px;
      display: flex;
      justify-content: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .controls-bottom {
      position: fixed;
      left: 12px;
      right: 12px;
      bottom: 12px;
      background: rgba(15, 23, 42, 0.88);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 14px;
      padding: 10px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      z-index: 12;
    }
    .pitch-row {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
    }
    .action-row {
      display: grid;
      grid-template-columns: 1fr 2fr 1fr;
      gap: 8px;
    }
    .btn-throw {
      background: #16a34a;
      border-color: #86efac;
      font-size: 15px;
      padding: 12px 10px;
    }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div class="hud-top">
    <div class="panel count-box">
      <span>球數<strong id="hud-count">0-0</strong></span>
      <span>出局<strong id="hud-out">0</strong></span>
      <span>失分<strong id="hud-runs">0</strong></span>
      <span>壓制率<strong id="hud-whiff">0%</strong></span>
    </div>
    <div class="panel cam-btns">
      <button id="cam-catcher" class="active" onclick="setCam('catcher')">捕手視角</button>
      <button id="cam-umpire" onclick="setCam('umpire')">主審高角</button>
      <button id="cam-broadcast" onclick="setCam('broadcast')">轉播全景</button>
      <button id="cam-free" onclick="setCam('free')">自由鏡頭</button>
    </div>
  </div>

  <div class="toast">
    <div class="verdict" id="toast-verdict">點九宮格選落點、挑球種，再按「暗號投出」</div>
    <div class="sub">
      <span id="stat-pitch">球種: --</span>
      <span id="stat-velo">球速: --</span>
      <span id="stat-break">位移: --</span>
      <span id="stat-note">打者傾向: 偏好紅中偏高直球</span>
    </div>
  </div>

  <div class="zone-overlay" id="zone-grid"></div>

  <div class="controls-bottom">
    <div class="pitch-row" id="pitch-btns">
      <button class="active" data-pitch="4s" onclick="selectPitch('4s')">四縫線 (152km/h)</button>
      <button data-pitch="sl" onclick="selectPitch('sl')">滑球 (138km/h)</button>
      <button data-pitch="cu" onclick="selectPitch('cu')">曲球 (124km/h)</button>
      <button data-pitch="ch" onclick="selectPitch('ch')">變速球 (134km/h)</button>
    </div>
    <div class="action-row">
      <button onclick="toggleBatterSide()" id="btn-side">打者: 右打</button>
      <button class="btn-throw" onclick="throwPitch()">⚾ 暗號投出</button>
      <button onclick="resetHalfInning()">重開半局</button>
    </div>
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

    const camera = new THREE.PerspectiveCamera(54, window.innerWidth / window.innerHeight, 0.1, 450);
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    wrap.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight('#ffffff', '#334155', 1.15));
    const sun = new THREE.DirectionalLight('#fffbeb', 1.4);
    sun.position.set(40, 85, 55);
    sun.castShadow = true;
    scene.add(sun);

    // 球場草地與紅土
    const ground = new THREE.Mesh(
      new THREE.CircleGeometry(165, 48),
      new THREE.MeshStandardMaterial({ color: '#2f855a', roughness: 0.92 })
    );
    ground.receiveShadow = true;
    scene.add(ground);

    const dirt = new THREE.Mesh(
      new THREE.RingGeometry(0.1, 30, 36, 1, -Math.PI / 4, Math.PI / 2),
      new THREE.MeshStandardMaterial({ color: '#c68b59', roughness: 0.95, side: THREE.DoubleSide })
    );
    dirt.position.z = 0.03;
    scene.add(dirt);

    // 全壘打牆
    const wallPts = [];
    const wallH = 3.6;
    for (let i = 0; i <= 32; i++) {
      const ang = THREE.MathUtils.degToRad(-45 + (90 * i) / 32);
      const r = 104 + 16 * Math.cos(ang);
      wallPts.push(new THREE.Vector3(r * Math.sin(ang), r * Math.cos(ang), 0));
    }
    const wallGeo = new THREE.BufferGeometry();
    const wPos = [];
    for (let i = 0; i < wallPts.length - 1; i++) {
      const a = wallPts[i], b = wallPts[i + 1];
      wPos.push(a.x, a.y, 0, b.x, b.y, 0, b.x, b.y, wallH, a.x, a.y, 0, b.x, b.y, wallH, a.x, b.y, wallH);
    }
    wallGeo.setAttribute('position', new THREE.Float32BufferAttribute(wPos, 3));
    wallGeo.computeVertexNormals();
    scene.add(new THREE.Mesh(wallGeo, new THREE.MeshStandardMaterial({ color: '#1e3a8a', side: THREE.DoubleSide })));

    // 精緻立體球員
    function createPlayer(jerseyHex, capHex, yaw = 0, withGlove = true) {
      const g = new THREE.Group();
      const jerseyMat = new THREE.MeshStandardMaterial({ color: jerseyHex, roughness: 0.65 });
      const pantsMat = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.8 });
      const skinMat = new THREE.MeshStandardMaterial({ color: '#f1c27d', roughness: 0.7 });
      const capMat = new THREE.MeshStandardMaterial({ color: capHex, roughness: 0.5 });

      const legGeo = new THREE.CylinderGeometry(0.11, 0.09, 0.88, 10);
      legGeo.rotateX(Math.PI / 2);
      const lLeg = new THREE.Mesh(legGeo, pantsMat); lLeg.position.set(-0.2, 0, 0.44);
      const rLeg = new THREE.Mesh(legGeo, pantsMat); rLeg.position.set(0.2, 0, 0.44);

      const torso = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.36, 0.76), jerseyMat);
      torso.position.set(0, 0, 1.24); torso.castShadow = true;

      const head = new THREE.Mesh(new THREE.SphereGeometry(0.23, 14, 14), skinMat);
      head.position.set(0, 0, 1.86);

      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.245, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.58), capMat);
      cap.position.set(0, 0, 1.89);

      const brim = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.24, 0.05), capMat);
      brim.position.set(0, 0.24, 1.88);

      g.add(lLeg, rLeg, torso, head, cap, brim);
      if (withGlove) {
        const glove = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.3, 0.3), new THREE.MeshStandardMaterial({ color: '#78350f', roughness: 0.85 }));
        glove.position.set(-0.45, 0.45, 1.2);
        g.add(glove);
      }
      g.rotation.z = yaw;
      return g;
    }

    const batter = createPlayer('#dc2626', '#7f1d1d', 0, false);
    const pitcher = createPlayer('#1d4ed8', '#0f172a', Math.PI, true);
    pitcher.position.set(0, 18.44, 0.25);

    const fielders = [
      [20.5, 23, Math.PI * 0.8], [11.5, 36, Math.PI], [-11.5, 36, Math.PI], [-20.5, 23, -Math.PI * 0.8],
      [-42, 74, Math.PI * 0.9], [0, 86, Math.PI], [42, 74, -Math.PI * 0.9],
    ].map(([x, y, yaw]) => { const p = createPlayer('#0d9488', '#134e4a', yaw, true); p.position.set(x, y, 0); return p; });
    scene.add(batter, pitcher, ...fielders);

    // 捕手手套目標標記（3D 場上顯示暗號位置）
    const targetMarker = new THREE.Mesh(
      new THREE.RingGeometry(0.18, 0.28, 24),
      new THREE.MeshBasicMaterial({ color: '#4ade80', side: THREE.DoubleSide })
    );
    targetMarker.position.set(0, 0.1, 1.0);
    scene.add(targetMarker);

    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.16, 14, 14), new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.25 }));
    scene.add(ball);

    const trailPts = [];
    const trailGeo = new THREE.BufferGeometry();
    const trailLine = new THREE.Line(trailGeo, new THREE.LineBasicMaterial({ color: '#38bdf8' }));
    scene.add(trailLine);

    // 球種設定
    const PITCH_SPECS = {
      '4s': { name: '四縫線直球', baseVelo: 152, dx: 0.0, dz: 0.0, whiffBonus: 0.08 },
      'sl': { name: '滑球', baseVelo: 138, dx: -0.36, dz: -0.08, whiffBonus: 0.18 },
      'cu': { name: '曲球', baseVelo: 124, dx: -0.14, dz: -0.34, whiffBonus: 0.20 },
      'ch': { name: '變速球', baseVelo: 134, dx: -0.22, dz: -0.16, whiffBonus: 0.15 },
    };

    // 九宮格落點（欄 0,1,2 -> x; 列 0,1,2 -> z）
    const ZONES = [
      { label: '高角內', x: -0.45, z: 1.48, inZone: true },
      { label: '高角中', x: 0.0,   z: 1.48, inZone: true },
      { label: '高角外', x: 0.45,  z: 1.48, inZone: true },
      { label: '腰帶內', x: -0.45, z: 1.05, inZone: true },
      { label: '紅中',   x: 0.0,   z: 1.05, inZone: true },
      { label: '腰帶外', x: 0.45,  z: 1.05, inZone: true },
      { label: '低角內', x: -0.45, z: 0.62, inZone: true },
      { label: '低角中', x: 0.0,   z: 0.62, inZone: true },
      { label: '低角外', x: 0.45,  z: 0.62, inZone: true },
    ];

    let selectedZoneIdx = 8; // 預設低角外
    let selectedPitch = '4s';
    let isRightBatter = true;
    let camMode = 'catcher';

    let phase = 'idle'; // idle | pitching | hit
    let tPitch = 0;
    let startBall = new THREE.Vector3(0, 18.44, 1.75);
    let endBall = new THREE.Vector3(0.45, 0, 0.62);
    let ballPos = startBall.clone();
    let ballVel = new THREE.Vector3();
    let lastPitchType = '4s';
    let lastVelo = 152;

    let balls = 0, strikes = 0, outs = 0, runs = 0, pitchesThrown = 0, whiffsOrOuts = 0;

    // 建構九宮格按鈕
    const zoneGrid = document.getElementById('zone-grid');
    ZONES.forEach((z, idx) => {
      const btn = document.createElement('button');
      btn.className = 'zone-cell' + (idx === selectedZoneIdx ? ' selected' : '');
      btn.textContent = z.label;
      btn.onclick = () => {
        selectedZoneIdx = idx;
        document.querySelectorAll('.zone-cell').forEach((el, i) => el.classList.toggle('selected', i === idx));
        updateTargetMarker();
      };
      zoneGrid.appendChild(btn);
    });

    function updateBatterPose() {
      const bx = isRightBatter ? -1.18 : 1.18;
      batter.position.set(bx, 0, 0);
      document.getElementById('btn-side').textContent = `打者: ${isRightBatter ? '右打' : '左打'}`;
    }

    function updateTargetMarker() {
      const z = ZONES[selectedZoneIdx];
      targetMarker.position.set(z.x, 0.05, z.z);
    }

    updateBatterPose();
    updateTargetMarker();

    window.selectPitch = (p) => {
      selectedPitch = p;
      document.querySelectorAll('#pitch-btns button').forEach(b => b.classList.toggle('active', b.dataset.pitch === p));
    };

    window.toggleBatterSide = () => {
      isRightBatter = !isRightBatter;
      updateBatterPose();
    };

    window.setCam = (m) => {
      camMode = m;
      for (const id of ['catcher', 'umpire', 'broadcast', 'free']) {
        document.getElementById('cam-' + id).classList.toggle('active', id === m);
      }
      document.getElementById('zone-grid').classList.toggle('hidden', m !== 'catcher');
    };

    window.resetHalfInning = () => {
      balls = 0; strikes = 0; outs = 0; runs = 0; pitchesThrown = 0; whiffsOrOuts = 0;
      phase = 'idle';
      updateHud();
      document.getElementById('toast-verdict').textContent = '新半局開始！請下達配球暗號';
    };

    function updateHud() {
      document.getElementById('hud-count').textContent = `${balls}-${strikes}`;
      document.getElementById('hud-out').textContent = outs;
      document.getElementById('hud-runs').textContent = runs;
      const rate = pitchesThrown ? Math.round((whiffsOrOuts / pitchesThrown) * 100) : 0;
      document.getElementById('hud-whiff').textContent = `${rate}%`;
    }

    window.throwPitch = () => {
      if (phase !== 'idle') return;
      const spec = PITCH_SPECS[selectedPitch];
      const z = ZONES[selectedZoneIdx];
      const sideSign = isRightBatter ? 1 : -1;

      lastPitchType = selectedPitch;
      lastVelo = Math.round(spec.baseVelo + (Math.random() - 0.5) * 4);
      const actualX = THREE.MathUtils.clamp(z.x + spec.dx * sideSign + (Math.random() - 0.5) * 0.14, -0.95, 0.95);
      const actualZ = THREE.MathUtils.clamp(z.z + spec.dz + (Math.random() - 0.5) * 0.14, 0.25, 1.85);

      startBall.set(0.15 * sideSign, 18.44, 1.78);
      endBall.set(actualX, 0, actualZ);
      ballPos.copy(startBall);
      trailPts.length = 0;
      tPitch = 0;
      phase = 'pitching';
      pitchesThrown += 1;

      document.getElementById('stat-pitch').textContent = `球種: ${spec.name}`;
      document.getElementById('stat-velo').textContent = `球速: ${lastVelo} km/h`;
      document.getElementById('stat-break').textContent = `位移: ${(spec.dx * sideSign * 100).toFixed(0)}cm / ${(spec.dz * 100).toFixed(0)}cm`;
    };

    function resolvePitchOutcome() {
      const spec = PITCH_SPECS[lastPitchType];
      const z = ZONES[selectedZoneIdx];
      const isMiddleHot = (selectedZoneIdx === 4 || selectedZoneIdx === 1) && lastPitchType === '4s';
      const swingProb = isMiddleHot ? 0.86 : 0.56;
      const swings = Math.random() < swingProb;

      if (!swings) {
        if (Math.abs(endBall.x) <= 0.55 && endBall.z >= 0.48 && endBall.z <= 1.56) {
          strikes += 1;
          whiffsOrOuts += 1;
          document.getElementById('toast-verdict').textContent = '👀 好球進壘！打者看球';
        } else {
          balls += 1;
          document.getElementById('toast-verdict').textContent = '壞球吊中！打者沒出棒';
        }
        checkCountEnd();
        phase = 'idle';
        updateHud();
        return;
      }

      const whiffChance = (isMiddleHot ? 0.08 : 0.24) + spec.whiffBonus;
      if (Math.random() < whiffChance) {
        strikes += 1;
        whiffsOrOuts += 1;
        document.getElementById('toast-verdict').textContent = '💨 揮空三振/好球！配球成功';
        checkCountEnd();
        phase = 'idle';
        updateHud();
        return;
      }

      // 被打中：依是否紅中直球決定長打或出局
      const ev = isMiddleHot ? 156 + Math.random() * 20 : 116 + Math.random() * 26;
      const la = isMiddleHot ? 22 + Math.random() * 14 : 6 + Math.random() * 20;
      const sa = (isRightBatter ? 1 : -1) * (-25 + Math.random() * 55);
      const speedMs = ev / 3.6;
      ballVel.set(
        speedMs * Math.cos(THREE.MathUtils.degToRad(la)) * Math.sin(THREE.MathUtils.degToRad(sa)),
        speedMs * Math.cos(THREE.MathUtils.degToRad(la)) * Math.cos(THREE.MathUtils.degToRad(sa)),
        speedMs * Math.sin(THREE.MathUtils.degToRad(la))
      );
      phase = 'hit';
      document.getElementById('toast-verdict').textContent = `💥 打者擊出！初速 ${ev.toFixed(0)} km/h`;
    }

    function checkCountEnd() {
      if (strikes >= 3) {
        outs += 1; balls = 0; strikes = 0;
        document.getElementById('toast-verdict').textContent = '🔥 三振出局 (K)！';
      } else if (balls >= 4) {
        balls = 0; strikes = 0;
        document.getElementById('toast-verdict').textContent = '四壞保送 (BB)';
      }
      if (outs >= 3) {
        document.getElementById('toast-verdict').textContent = `守備結束！本局失 ${runs} 分`;
        outs = 0; balls = 0; strikes = 0;
      }
    }

    // 自由鏡頭觸控
    let freeDist = 30, freeYaw = 0, freePitch = 0.45, lastTouch = null, pinchStart = null;
    wrap.addEventListener('touchstart', (e) => {
      if (camMode !== 'free') return;
      if (e.touches.length === 1) lastTouch = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      if (e.touches.length === 2) pinchStart = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    }, { passive: true });
    wrap.addEventListener('touchmove', (e) => {
      if (camMode !== 'free') return;
      if (e.touches.length === 1 && lastTouch) {
        freeYaw -= (e.touches[0].clientX - lastTouch.x) * 0.008;
        freePitch = THREE.MathUtils.clamp(freePitch + (e.touches[0].clientY - lastTouch.y) * 0.006, 0.08, 1.25);
        lastTouch = { x: e.touches[0].clientX, y: e.touches[0].clientY };
      } else if (e.touches.length === 2 && pinchStart) {
        const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
        freeDist = THREE.MathUtils.clamp(freeDist * (pinchStart / d), 8, 110);
        pinchStart = d;
      }
    }, { passive: true });

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);

      if (phase === 'pitching') {
        tPitch += dt * (lastVelo / 142) * 1.15;
        const u = Math.min(tPitch, 1);
        ballPos.lerpVectors(startBall, endBall, u);
        ballPos.z += Math.sin(u * Math.PI) * 0.16;
        if (tPitch >= 1) resolvePitchOutcome();
      } else if (phase === 'hit') {
        ballVel.z -= 9.81 * dt;
        ballPos.addScaledVector(ballVel, dt);
        const dist = Math.hypot(ballPos.x, ballPos.y);
        const ang = THREE.MathUtils.radToDeg(Math.atan2(ballPos.x, ballPos.y));
        if (dist >= 112 && ballPos.z >= wallH && Math.abs(ang) <= 45) {
          runs += 1; balls = 0; strikes = 0; phase = 'idle';
          document.getElementById('toast-verdict').textContent = `🚀 被扛出全壘打牆 (${dist.toFixed(0)}m)！`;
          updateHud();
        } else if (ballPos.z <= 0) {
          ballPos.z = 0;
          balls = 0; strikes = 0; phase = 'idle';
          if (Math.abs(ang) > 45) {
            document.getElementById('toast-verdict').textContent = '❌ 界外球';
          } else if (dist > 62) {
            runs += 1;
            document.getElementById('toast-verdict').textContent = `⚾ 外野安打 (${dist.toFixed(0)}m)`;
          } else {
            outs += 1; whiffsOrOuts += 1;
            document.getElementById('toast-verdict').textContent = '🧤 守備抓到出局！';
          }
          if (outs >= 3) { outs = 0; }
          updateHud();
        }
      }

      ball.position.copy(ballPos);
      if (phase !== 'idle') {
        trailPts.push(ballPos.clone());
        if (trailPts.length > 75) trailPts.shift();
        trailGeo.setFromPoints(trailPts);
      }

      if (camMode === 'catcher') {
        camera.position.set(0, -3.5, 1.48);
        camera.lookAt(0, 18.4, 1.32);
      } else if (camMode === 'umpire') {
        camera.position.set(0, -5.8, 3.3);
        camera.lookAt(0, 16, 1.1);
      } else if (camMode === 'broadcast') {
        camera.position.set(0, -28, 16);
        camera.lookAt(0, 44, 2);
      } else {
        camera.position.set(
          freeDist * Math.cos(freePitch) * Math.sin(freeYaw),
          -freeDist * Math.cos(freePitch) * Math.cos(freeYaw) + 22,
          Math.max(1.2, freeDist * Math.sin(freePitch))
        );
        camera.lookAt(0, 22, 1.2);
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
