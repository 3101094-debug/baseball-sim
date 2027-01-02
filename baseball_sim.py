import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="MLB 轉播風捕手配球 3D", page_icon="⚾", layout="wide")

st.markdown(
    """
    <style>
        .block-container { padding: 0.25rem !important; max-width: 100% !important; }
        header[data-testid="stHeader"] { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
)

GAME_HTML = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <style>
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; user-select: none; }
    html, body {
      margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
      background: #0b1320;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans TC", sans-serif;
      color: #f8fafc;
    }
    #canvas-wrap { position: fixed; inset: 0; }

    #strike-zone {
      position: fixed;
      left: 50%; top: 43%;
      transform: translate(-50%, -50%);
      width: min(154px, 38vw);
      height: min(192px, 46vw);
      border: 2px solid rgba(255,255,255,0.92);
      border-radius: 3px;
      box-shadow: 0 0 0 1px rgba(15,23,42,0.55), inset 0 0 0 1px rgba(255,255,255,0.18);
      z-index: 14;
      cursor: crosshair;
      background: rgba(255,255,255,0.03);
      touch-action: none;
    }
    #strike-zone::before, #strike-zone::after {
      content: ""; position: absolute; background: rgba(255,255,255,0.22); pointer-events: none;
    }
    #strike-zone::before {
      left: 33.33%; right: 33.33%; top: 0; bottom: 0;
      border-left: 1px dashed rgba(255,255,255,0.28);
      border-right: 1px dashed rgba(255,255,255,0.28);
    }
    #strike-zone::after {
      top: 33.33%; bottom: 33.33%; left: 0; right: 0;
      border-top: 1px dashed rgba(255,255,255,0.28);
      border-bottom: 1px dashed rgba(255,255,255,0.28);
    }

    #target-mitt {
      position: fixed;
      width: 44px; height: 44px;
      margin-left: -22px; margin-top: -22px;
      border-radius: 50%;
      border: 2.5px solid #fde047;
      background: radial-gradient(circle, rgba(180,83,9,0.92) 38%, rgba(124,45,18,0.96) 72%, rgba(250,204,21,0.35) 100%);
      box-shadow: 0 0 14px rgba(250,204,21,0.6);
      pointer-events: none;
      z-index: 16;
      transition: transform 0.12s ease-out;
    }
    #target-mitt.catch-hit { transform: scale(1.28); }

    #pitch-wheel {
      position: fixed;
      left: 10px; right: 10px; bottom: 112px;
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px;
      z-index: 19;
    }
    .p-node {
      background: rgba(15, 23, 42, 0.88);
      border: 1.5px solid rgba(255,255,255,0.35);
      border-radius: 10px; padding: 6px 4px; cursor: pointer; text-align: center;
    }
    .p-node.active {
      background: rgba(2, 132, 199, 0.95);
      border-color: #7dd3fc;
      box-shadow: 0 0 12px rgba(56,189,248,0.65);
    }
    .p-node .code { font-size: 12px; font-weight: 900; color: #fde047; display: block; }
    .p-node .spd { font-size: 9.5px; color: #e2e8f0; display: block; line-height: 1.2; }

    #diamond-map {
      position: fixed; top: 10px; right: 10px; width: 78px; height: 78px;
      background: rgba(15, 23, 42, 0.78);
      border: 1px solid rgba(255,255,255,0.22); border-radius: 12px; z-index: 20;
    }
    .diamond-rot {
      position: absolute; left: 50%; top: 53%; width: 40px; height: 40px;
      transform: translate(-50%, -50%) rotate(45deg);
      border: 1.8px solid rgba(255,255,255,0.68); background: rgba(34, 197, 94, 0.25);
    }
    .base { position: absolute; width: 10px; height: 10px; background: #475569; border: 1.5px solid #fff; }
    .base.on { background: #fde047; box-shadow: 0 0 8px #fde047; }
    .b-2 { top: -5px; left: -5px; } .b-1 { top: -5px; right: -5px; }
    .b-3 { bottom: -5px; left: -5px; } .b-h { bottom: -5px; right: -5px; background: #fff; }

    #top-controls {
      position: fixed; top: 10px; left: 10px;
      display: flex; gap: 6px; flex-wrap: wrap; max-width: calc(100vw - 102px); z-index: 20;
    }
    .mini-btn {
      background: rgba(15,23,42,0.82); border: 1px solid rgba(255,255,255,0.25);
      color: #fff; border-radius: 8px; padding: 6px 9px; font-size: 12px; font-weight: 700; cursor: pointer;
    }
    .mini-btn.go { background: #dc2626; border-color: #fca5a5; }
    .mini-btn.replay { background: #0369a1; border-color: #7dd3fc; }

    #scoreboard {
      position: fixed; left: 10px; right: 10px; bottom: 38px;
      background: rgba(15, 23, 42, 0.92); border: 1px solid rgba(255,255,255,0.22);
      border-radius: 8px; overflow: hidden; font-size: 11px; z-index: 22;
      display: grid; grid-template-columns: 1.2fr 1fr;
    }
    .sb-col { padding: 4px 8px; }
    .sb-row { display: flex; justify-content: space-between; align-items: center; line-height: 1.45; }
    .sb-bat { color: #fca5a5; font-weight: 800; }
    .sb-pit { color: #93c5fd; }
    .sb-right {
      border-left: 1px solid rgba(255,255,255,0.14);
      display: flex; flex-direction: column; justify-content: center; gap: 2px;
      font-weight: 800; font-size: 12px;
    }
    .dots { display: inline-flex; gap: 4px; vertical-align: middle; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: #334155; border: 1px solid #94a3b8; }
    .dot.on { background: #ef4444; border-color: #fca5a5; }

    #cc-bar {
      position: fixed; left: 0; right: 0; bottom: 0; height: 34px;
      background: rgba(0, 0, 0, 0.92); display: flex; align-items: center; justify-content: center;
      padding: 0 10px; font-size: 12px; font-weight: 700; color: #fef08a; z-index: 25;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div id="top-controls">
    <button class="mini-btn go" onclick="throwPitch()">⚾ 投球</button>
    <button class="mini-btn replay" onclick="replayLastPitch()">↺ 重播</button>
    <button class="mini-btn" onclick="toggleSide()" id="btn-side">打者: R</button>
    <button class="mini-btn" onclick="resetHalf()">重開</button>
  </div>

  <div id="diamond-map">
    <div class="diamond-rot">
      <div class="base b-2" id="base-2"></div>
      <div class="base b-1" id="base-1"></div>
      <div class="base b-3" id="base-3"></div>
      <div class="base b-h"></div>
    </div>
  </div>

  <div id="strike-zone"></div>
  <div id="target-mitt"></div>

  <div id="pitch-wheel">
    <button class="p-node active" data-p="4s" onclick="pickPitch('4s')"><span class="code">4SFB</span><span class="spd">96 mph</span></button>
    <button class="p-node" data-p="sl" onclick="pickPitch('sl')"><span class="code">SL</span><span class="spd">86 mph</span></button>
    <button class="p-node" data-p="cb" onclick="pickPitch('cb')"><span class="code">CB</span><span class="spd">77 mph</span></button>
    <button class="p-node" data-p="ch" onclick="pickPitch('ch')"><span class="code">CH</span><span class="spd">84 mph</span></button>
  </div>

  <div id="scoreboard">
    <div class="sb-col">
      <div class="sb-row sb-bat"><span>#7 Y. GALAN</span><span id="sb-avg">.268</span></div>
      <div class="sb-row sb-pit"><span>P YU-MIN LIN</span><span id="sb-pc">PC: 0</span></div>
    </div>
    <div class="sb-col sb-right">
      <div class="sb-row"><span>AWAY <b id="sb-away">0</b></span><span>HOME <b id="sb-home">0</b></span></div>
      <div class="sb-row">
        <span>OUT <span class="dots"><span class="dot" id="out-1"></span><span class="dot" id="out-2"></span></span></span>
        <span id="sb-count" style="color:#fde047;">0-0</span>
      </div>
    </div>
  </div>

  <div id="cc-bar">CC: 點好球帶擺手套、選球種，按「⚾ 投球」開始配球對決</div>

  <script type="importmap">
    { "imports": { "three": "https://unpkg.com/three@0.169.0/build/three.module.js" } }
  </script>
  <script type="module">
    import * as THREE from 'three';

    const wrap = document.getElementById('canvas-wrap');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#6db3e8');
    scene.fog = new THREE.Fog('#b8dcf5', 95, 270);

    const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 380);
    camera.position.set(0.0, -3.5, 1.48);
    camera.lookAt(0.0, 18.4, 1.22);
    camera.updateMatrixWorld();

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    wrap.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight('#ffffff', '#6b4f35', 1.25));
    const sun = new THREE.DirectionalLight('#fff7ed', 1.5);
    sun.position.set(28, 55, 45);
    scene.add(sun);

    const grass = new THREE.Mesh(
      new THREE.CircleGeometry(165, 48),
      new THREE.MeshStandardMaterial({ color: '#3b873e', roughness: 0.92 })
    );
    scene.add(grass);

    const dirt = new THREE.Mesh(
      new THREE.CircleGeometry(34, 48),
      new THREE.MeshStandardMaterial({ color: '#c48352', roughness: 0.95 })
    );
    dirt.position.set(0, 14, 0.01);
    scene.add(dirt);

    // 界外線與全壘打牆弧線
    const foulMat = new THREE.LineBasicMaterial({ color: '#ffffff' });
    const foulLine = new THREE.LineSegments(
      new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(0, 0, 0.04), new THREE.Vector3(-88, 88, 0.04),
        new THREE.Vector3(0, 0, 0.04), new THREE.Vector3(88, 88, 0.04),
      ]),
      foulMat
    );
    scene.add(foulLine);

    const rockMat = new THREE.MeshStandardMaterial({ color: '#a86b4f', roughness: 0.9 });
    for (let i = -7; i <= 7; i++) {
      const h = 9 + ((i * 13 + 99) % 11);
      const mesa = new THREE.Mesh(new THREE.BoxGeometry(15, 7, h), rockMat);
      mesa.position.set(i * 15, 118 + (Math.abs(i) % 2) * 5, h / 2 - 1);
      scene.add(mesa);
    }

    function buildBatMesh() {
      const bat = new THREE.Group();
      const woodMat = new THREE.MeshStandardMaterial({ color: '#c68b59', roughness: 0.48 });
      const gripMat = new THREE.MeshStandardMaterial({ color: '#1f2937', roughness: 0.85 });

      const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.038, 0.34, 10), gripMat);
      grip.position.set(0, 0.17, 0);
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.034, 0.68, 12), woodMat);
      shaft.position.set(0, 0.68, 0);
      const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.046, 0.46, 14), woodMat);
      barrel.position.set(0, 1.24, 0);

      bat.add(grip, shaft, barrel);
      return bat;
    }

    function buildPlayer(jersey, pants, helmet, isBatter = false, withGlove = false) {
      const g = new THREE.Group();
      const jMat = new THREE.MeshStandardMaterial({ color: jersey, roughness: 0.65 });
      const pMat = new THREE.MeshStandardMaterial({ color: pants, roughness: 0.8 });
      const sMat = new THREE.MeshStandardMaterial({ color: '#e5b887', roughness: 0.72 });
      const hMat = new THREE.MeshStandardMaterial({ color: helmet, roughness: 0.4 });

      const legGeo = new THREE.CylinderGeometry(0.13, 0.1, 0.96, 10);
      legGeo.rotateX(Math.PI / 2);
      const lLeg = new THREE.Mesh(legGeo, pMat); lLeg.position.set(-0.22, 0, 0.48);
      const rLeg = new THREE.Mesh(legGeo, pMat); rLeg.position.set(0.22, 0, 0.48);
      g.add(lLeg, rLeg);

      const upper = new THREE.Group();
      upper.position.set(0, 0, 0.95);

      const torso = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.42, 0.84), jMat);
      torso.position.set(0, 0, 0.39);
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.24, 14, 14), sMat);
      head.position.set(0, 0, 1.03);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.26, 14, 12), hMat);
      cap.position.set(0, -0.02, 1.07);
      const brim = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.24, 0.05), hMat);
      brim.position.set(0, 0.24, 1.05);
      upper.add(torso, head, cap, brim);

      if (withGlove) {
        const glove = new THREE.Mesh(
          new THREE.BoxGeometry(0.32, 0.28, 0.32),
          new THREE.MeshStandardMaterial({ color: '#9a3412', roughness: 0.8 })
        );
        glove.position.set(-0.52, 0.26, 0.44);
        upper.add(glove);
      }

      if (isBatter) {
        const handsPivot = new THREE.Group();
        handsPivot.position.set(-0.36, 0.14, 0.56);

        const armGeo = new THREE.CylinderGeometry(0.068, 0.06, 0.46, 8);
        const lArm = new THREE.Mesh(armGeo, jMat);
        lArm.position.set(-0.08, -0.04, -0.18); lArm.rotation.set(0.45, 0, 0.35);
        const rArm = new THREE.Mesh(armGeo, jMat);
        rArm.position.set(0.14, -0.02, -0.16); rArm.rotation.set(0.38, 0, -0.35);

        const bat = buildBatMesh();
        bat.rotation.set(-0.55, 0.18, 0.62);
        handsPivot.add(lArm, rArm, bat);
        upper.add(handsPivot);
        g.userData.handsPivot = handsPivot;
        g.userData.bat = bat;
      }

      g.add(upper);
      g.userData.upper = upper;
      return g;
    }

    const batter = buildPlayer('#6b2d3b', '#d6d3d1', '#1e293b', true, false);
    batter.position.set(1.22, -0.22, 0);
    scene.add(batter);

    const pitcher = buildPlayer('#f8fafc', '#1e293b', '#1e3a8a', false, true);
    pitcher.position.set(0, 18.44, 0.22);
    pitcher.rotation.z = Math.PI;
    scene.add(pitcher);

    // 內野手（1B, 2B, SS, 3B）與外野手（LF, CF, RF）
    const defenders = [
      [21.0, 23.0, 0.05, Math.PI * 0.85],
      [11.5, 35.5, 0.05, Math.PI],
      [-11.5, 35.5, 0.05, Math.PI],
      [-21.0, 23.0, 0.05, -Math.PI * 0.85],
      [-42.0, 74.0, 0.05, Math.PI * 0.9],
      [0.0, 86.0, 0.05, Math.PI],
      [42.0, 74.0, 0.05, -Math.PI * 0.9],
    ].map(([x, y, z, yaw]) => {
      const p = buildPlayer('#0f766e', '#e2e8f0', '#134e4a', false, true);
      p.position.set(x, y, z);
      p.rotation.z = yaw;
      scene.add(p);
      return p;
    });

    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.115, 16, 16),
      new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.22 })
    );
    ball.position.set(0, 18.44, 1.72);
    scene.add(ball);

    const trailGeo = new THREE.BufferGeometry();
    const trailMat = new THREE.LineBasicMaterial({ color: '#38bdf8' });
    const trailLine = new THREE.Line(trailGeo, trailMat);
    scene.add(trailLine);

    const hitTrailGeo = new THREE.BufferGeometry();
    const hitTrailLine = new THREE.Line(hitTrailGeo, new THREE.LineBasicMaterial({ color: '#ef4444' }));
    scene.add(hitTrailLine);

    const locRing = new THREE.Mesh(
      new THREE.RingGeometry(0.10, 0.17, 24),
      new THREE.MeshBasicMaterial({ color: '#fde047', side: THREE.DoubleSide })
    );
    locRing.visible = false;
    scene.add(locRing);

    const PITCH_DATA = {
      '4s': { name: '四縫線直球', mph: 96.5, bx: 0.00,  bz:  0.14, color: '#ef4444', whiff: 0.12 },
      'sl': { name: '滑球',       mph: 86.2, bx: -0.78, bz: -0.22, color: '#f59e0b', whiff: 0.25 },
      'cb': { name: '曲球',       mph: 77.4, bx: -0.28, bz: -0.92, color: '#a78bfa', whiff: 0.28 },
      'ch': { name: '變速球',     mph: 84.0, bx:  0.42, bz: -0.46, color: '#34d399', whiff: 0.21 },
    };

    let targetNormX = 0.0, targetNormY = 0.0;
    let pitchKey = '4s';
    let isRight = true;
    let balls = 0, strikes = 0, outs = 0, awayRuns = 0, homeRuns = 0, pitchCount = 0;
    let runners = [false, false, false];

    let phase = 'idle'; // idle | pitching | hit_flight
    let tPitch = 0, tHit = 0;
    let lastPitchPlan = null, currentPlan = null;
    let trailPts = [], hitPts = [];
    let hitStart = new THREE.Vector3(), hitVel = new THREE.Vector3();

    const zoneEl = document.getElementById('strike-zone');
    const mittEl = document.getElementById('target-mitt');
    const raycaster = new THREE.Raycaster();
    const platePlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);

    function screenToPlateWorld(clientX, clientY) {
      const rect = renderer.domElement.getBoundingClientRect();
      const ndc = new THREE.Vector2(
        ((clientX - rect.left) / rect.width) * 2 - 1,
        -((clientY - rect.top) / rect.height) * 2 + 1
      );
      raycaster.setFromCamera(ndc, camera);
      const hit = new THREE.Vector3();
      if (raycaster.ray.intersectPlane(platePlane, hit)) {
        return {
          x: THREE.MathUtils.clamp(hit.x, -1.15, 1.15),
          z: THREE.MathUtils.clamp(hit.z, 0.35, 1.95),
        };
      }
      return { x: targetNormX * 0.52, z: 1.05 + targetNormY * 0.48 };
    }

    function syncMittUI() {
      const rect = zoneEl.getBoundingClientRect();
      mittEl.style.left = (rect.left + rect.width * (0.5 + targetNormX * 0.5)) + 'px';
      mittEl.style.top = (rect.top + rect.height * (0.5 - targetNormY * 0.5)) + 'px';
    }

    function setTargetFromClient(clientX, clientY) {
      const rect = zoneEl.getBoundingClientRect();
      targetNormX = Math.max(-1.35, Math.min(1.35, ((clientX - rect.left) / rect.width - 0.5) * 2));
      targetNormY = Math.max(-1.35, Math.min(1.35, (0.5 - (clientY - rect.top) / rect.height) * 2));
      syncMittUI();
    }

    let dragging = false;
    zoneEl.addEventListener('pointerdown', (e) => { dragging = true; setTargetFromClient(e.clientX, e.clientY); });
    window.addEventListener('pointermove', (e) => { if (dragging) setTargetFromClient(e.clientX, e.clientY); });
    window.addEventListener('pointerup', () => { dragging = false; });
    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
      syncMittUI();
    });
    syncMittUI();

    window.pickPitch = (k) => {
      pitchKey = k;
      document.querySelectorAll('.p-node').forEach(n => n.classList.toggle('active', n.dataset.p === k));
    };

    window.toggleSide = () => {
      isRight = !isRight;
      batter.position.x = isRight ? 1.22 : -1.22;
      batter.scale.x = isRight ? 1 : -1;
      document.getElementById('btn-side').textContent = `打者: ${isRight ? 'R' : 'L'}`;
    };

    function resetBatterPose() {
      batter.position.z = 0;
      batter.userData.upper.rotation.set(0, 0, 0);
      batter.userData.handsPivot.rotation.set(0, 0, 0);
      batter.userData.bat.rotation.set(-0.55, 0.18, 0.62);
    }

    function renderHUD() {
      document.getElementById('sb-count').textContent = `${balls}-${strikes}`;
      document.getElementById('sb-pc').textContent = `PC: ${pitchCount}`;
      document.getElementById('sb-away').textContent = awayRuns;
      document.getElementById('sb-home').textContent = homeRuns;
      document.getElementById('out-1').classList.toggle('on', outs >= 1);
      document.getElementById('out-2').classList.toggle('on', outs >= 2);
      document.getElementById('base-1').classList.toggle('on', runners[0]);
      document.getElementById('base-2').classList.toggle('on', runners[1]);
      document.getElementById('base-3').classList.toggle('on', runners[2]);
    }

    function advanceWalk() {
      if (runners[0] && runners[1] && runners[2]) homeRuns += 1;
      else if (runners[0] && runners[1]) runners[2] = true;
      else if (runners[0]) runners[1] = true;
      runners[0] = true;
    }

    function advanceHit(bases) {
      for (let b = 2; b >= 0; b--) {
        if (runners[b]) {
          if (b + bases >= 3) homeRuns += 1;
          else runners[b + bases] = true;
          runners[b] = false;
        }
      }
      if (bases === 4) homeRuns += 1;
      else runners[bases - 1] = true;
    }

    window.resetHalf = () => {
      balls = strikes = outs = homeRuns = pitchCount = 0;
      runners = [false, false, false];
      phase = 'idle'; lastPitchPlan = null;
      locRing.visible = false; trailPts = []; hitPts = [];
      trailGeo.setFromPoints([]); hitTrailGeo.setFromPoints([]);
      resetBatterPose(); renderHUD();
      document.getElementById('cc-bar').textContent = 'CC: 新半局開始，重新配球！';
    };

    function evalBallPos(plan, u) {
      const breakCurve = Math.pow(u, 2.2) * (1 - u);
      const x = THREE.MathUtils.lerp(plan.startX, plan.endX, u) + plan.breakX * breakCurve * 1.4;
      const y = THREE.MathUtils.lerp(18.44, 0.0, u);
      const z = THREE.MathUtils.lerp(plan.startZ, plan.endZ, u) + plan.breakZ * breakCurve * 1.4 + Math.sin(u * Math.PI) * 0.14;
      return new THREE.Vector3(x, y, Math.max(0.22, z));
    }

    function launchPlan(plan, isReplay = false) {
      currentPlan = plan;
      currentPlan.isReplay = isReplay;
      tPitch = 0; tHit = 0;
      phase = 'pitching';
      trailPts = []; hitPts = [];
      trailMat.color.set(plan.spec.color);
      trailGeo.setFromPoints([]); hitTrailGeo.setFromPoints([]);
      locRing.visible = false;
      resetBatterPose();
      const tag = isReplay ? '【重播】' : '';
      document.getElementById('cc-bar').textContent = `CC: ${tag}${plan.spec.name} ${plan.mph} mph｜${plan.willSwing ? '打者出棒' : '打者未出棒'}`;
    }

    window.throwPitch = () => {
      if (phase !== 'idle') return;
      const spec = PITCH_DATA[pitchKey];
      const s = isRight ? 1 : -1;
      const mph = (spec.mph + (Math.random() - 0.5) * 2.0).toFixed(1);

      const rect = zoneEl.getBoundingClientRect();
      const clientX = rect.left + rect.width * (0.5 + targetNormX * 0.5);
      const clientY = rect.top + rect.height * (0.5 - targetNormY * 0.5);
      const worldAim = screenToPlateWorld(clientX, clientY);

      const endX = THREE.MathUtils.clamp(worldAim.x + (Math.random() - 0.5) * 0.04, -1.0, 1.0);
      const endZ = THREE.MathUtils.clamp(worldAim.z + (Math.random() - 0.5) * 0.04, 0.42, 1.78);

      // 壓角好球：只要落點框線內或壓到球半徑邊緣都算好球
      const inZone = Math.abs(targetNormX) <= 1.18 && Math.abs(targetNormY) <= 1.18;
      const isMeatball = Math.abs(targetNormX) < 0.42 && Math.abs(targetNormY) < 0.42 && pitchKey === '4s';
      const willSwing = Math.random() < (inZone ? (isMeatball ? 0.88 : 0.66) : 0.25);

      const plan = {
        pitchKey, spec, mph,
        startX: 0.12 * s, startZ: 1.76,
        endX, endZ,
        breakX: spec.bx * s, breakZ: spec.bz,
        inZone, isMeatball, willSwing, outcomeMsg: '',
      };

      if (!willSwing) plan.outcomeType = inZone ? 'called_strike' : 'ball';
      else if (Math.random() < (inZone ? 0.15 : 0.48) + spec.whiff) plan.outcomeType = 'whiff';
      else if (isMeatball && Math.random() < 0.55) plan.outcomeType = 'hr';
      else if (Math.random() < 0.35) plan.outcomeType = 'hit';
      else plan.outcomeType = 'out';

      lastPitchPlan = plan;
      pitchCount += 1;
      launchPlan(plan, false);
    };

    window.replayLastPitch = () => {
      if (phase !== 'idle' || !lastPitchPlan) return;
      launchPlan(lastPitchPlan, true);
    };

    function startHitFlight(plan) {
      hitStart.set(plan.endX, 0.2, plan.endZ);
      const s = isRight ? 1 : -1;
      let ev = 132, la = 16, sa = s * 14;
      if (plan.outcomeType === 'hr') { ev = 174; la = 30; sa = s * 10; }
      else if (plan.outcomeType === 'hit') { ev = 152; la = 18; sa = s * (Math.random() * 50 - 25); }
      else { ev = 116; la = 10; sa = s * (Math.random() * 70 - 35); }

      const speedMs = ev / 3.6;
      hitVel.set(
        speedMs * Math.cos(THREE.MathUtils.degToRad(la)) * Math.sin(THREE.MathUtils.degToRad(sa)),
        speedMs * Math.cos(THREE.MathUtils.degToRad(la)) * Math.cos(THREE.MathUtils.degToRad(sa)),
        speedMs * Math.sin(THREE.MathUtils.degToRad(la))
      );
      tHit = 0;
      phase = 'hit_flight';
      document.getElementById('cc-bar').textContent = `CC: 擊出！初速 ${ev} km/h，仰角 ${la}°`;
    }

    function finishPitch(plan) {
      mittEl.classList.add('catch-hit');
      setTimeout(() => mittEl.classList.remove('catch-hit'), 160);
      locRing.position.set(plan.endX, 0.05, plan.endZ);
      locRing.visible = true;

      if (plan.isReplay) {
        phase = 'idle';
        document.getElementById('cc-bar').textContent = `CC: 【重播結束】${plan.outcomeMsg}`;
        return;
      }

      if (plan.outcomeType === 'hr' || plan.outcomeType === 'hit' || plan.outcomeType === 'out') {
        startHitFlight(plan);
        return;
      }

      phase = 'idle';
      let msg = '';
      if (plan.outcomeType === 'called_strike') {
        strikes += 1;
        msg = strikes >= 3 ? (outs += 1, balls = strikes = 0, 'ꓘ！壓角好球，站著不動遭三振！') : `壓角好球進壘 (${balls}-${strikes})`;
      } else if (plan.outcomeType === 'ball') {
        balls += 1;
        msg = balls >= 4 ? (balls = strikes = 0, advanceWalk(), '四壞球保送 (BB)！') : `壞球 (${balls}-${strikes})`;
      } else {
        strikes += 1;
        msg = strikes >= 3 ? (outs += 1, balls = strikes = 0, `揮空三振 (K)！${plan.spec.name} 壓制！`) : `揮棒落空好球 (${balls}-${strikes})`;
      }

      if (outs >= 3) { outs = 0; balls = strikes = 0; runners = [false, false, false]; msg += `｜三出局換場，失分 ${homeRuns}`; }
      plan.outcomeMsg = msg;
      document.getElementById('cc-bar').textContent = `CC: ${msg}`;
      renderHUD();
    }

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);

      if (phase === 'pitching' && currentPlan) {
        tPitch += dt * (parseFloat(currentPlan.mph) / 86) * 1.05;
        const u = Math.min(tPitch, 1);

        const p = evalBallPos(currentPlan, u);
        ball.position.copy(p);
        trailPts.push(p.clone());
        trailGeo.setFromPoints(trailPts);

        if (currentPlan.willSwing && u >= 0.48) {
          const s = (u - 0.48) / 0.52;
          const ease = Math.min(1, Math.pow(s, 0.72));
          batter.position.z = Math.sin(Math.min(1, s * 1.4) * Math.PI) * 0.06;
          batter.userData.upper.rotation.z = THREE.MathUtils.lerp(0.22, -1.48, ease);
          batter.userData.handsPivot.rotation.set(
            THREE.MathUtils.lerp(0.0, 0.35, ease),
            THREE.MathUtils.lerp(0.0, -0.45, ease),
            THREE.MathUtils.lerp(0.0, -0.95, ease)
          );
          batter.userData.bat.rotation.set(
            THREE.MathUtils.lerp(-0.55, 1.42, ease),
            THREE.MathUtils.lerp(0.18, -0.25, ease),
            THREE.MathUtils.lerp(0.62, -1.35, ease)
          );
        }

        if (tPitch >= 1) finishPitch(currentPlan);
      } else if (phase === 'hit_flight' && currentPlan) {
        tHit += dt * 1.45;
        const p = new THREE.Vector3(
          hitStart.x + hitVel.x * tHit,
          hitStart.y + hitVel.y * tHit,
          hitStart.z + hitVel.z * tHit - 0.5 * 9.81 * tHit * tHit
        );
        if (p.z <= 0.08) {
          p.z = 0.08;
          phase = 'idle';
          const dist = Math.hypot(p.x, p.y);
          let msg = '';
          if (currentPlan.outcomeType === 'hr') {
            advanceHit(4); balls = strikes = 0;
            msg = `全壘打牆外 (${dist.toFixed(0)}m)！失分 ${homeRuns}`;
          } else if (currentPlan.outcomeType === 'hit') {
            advanceHit(1); balls = strikes = 0;
            msg = `穿越外野安打 (${dist.toFixed(0)}m)，跑者推進！`;
          } else {
            outs += 1; balls = strikes = 0;
            msg = `內外野守備抓到出局 (${dist.toFixed(0)}m)！`;
          }
          if (outs >= 3) { outs = 0; balls = strikes = 0; runners = [false, false, false]; msg += `｜三出局換場`; }
          currentPlan.outcomeMsg = msg;
          document.getElementById('cc-bar').textContent = `CC: ${msg}`;
          renderHUD();
        }
        ball.position.copy(p);
        hitPts.push(p.clone());
        hitTrailGeo.setFromPoints(hitPts);
      }

      renderer.render(scene, camera);
    }
    animate();
  </script>
</body>
</html>
"""

components.html(GAME_HTML, height=680, scrolling=False)
