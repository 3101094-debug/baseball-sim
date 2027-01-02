import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="MLB 轉播風捕手配球 3D", page_icon="⚾", layout="wide")

st.markdown(
    """
    <style>
        .block-container { padding: 0.35rem !important; max-width: 100% !important; }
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

    /* 好球帶白框（可拖曳或點選落點） */
    #strike-zone {
      position: fixed;
      left: 50%; top: 47%;
      transform: translate(-50%, -50%);
      width: min(158px, 34vw);
      height: min(198px, 42vw);
      border: 2px solid rgba(255,255,255,0.88);
      border-radius: 3px;
      box-shadow: 0 0 0 1px rgba(15,23,42,0.5), inset 0 0 0 1px rgba(255,255,255,0.18);
      z-index: 14;
      cursor: crosshair;
      background: rgba(255,255,255,0.03);
    }
    #strike-zone::before, #strike-zone::after {
      content: ""; position: absolute; background: rgba(255,255,255,0.22); pointer-events: none;
    }
    #strike-zone::before { left: 33.33%; right: 33.33%; top: 0; bottom: 0; border-left: 1px dashed rgba(255,255,255,0.25); border-right: 1px dashed rgba(255,255,255,0.25); }
    #strike-zone::after { top: 33.33%; bottom: 33.33%; left: 0; right: 0; border-top: 1px dashed rgba(255,255,255,0.25); border-bottom: 1px dashed rgba(255,255,255,0.25); }

    /* 手套目標點（在好球帶內外都可擺） */
    #target-mitt {
      position: fixed;
      width: 44px; height: 44px;
      margin-left: -22px; margin-top: -22px;
      border-radius: 50%;
      border: 2.5px solid #fde047;
      background: radial-gradient(circle, rgba(180,83,9,0.88) 38%, rgba(124,45,18,0.95) 72%, rgba(250,204,21,0.35) 100%);
      box-shadow: 0 0 14px rgba(250,204,21,0.55);
      pointer-events: none;
      z-index: 16;
      transition: left 0.08s ease-out, top 0.08s ease-out, transform 0.14s ease-out;
    }
    #target-mitt.pop { transform: scale(1.22); }

    /* 球種轉盤（仿參考圖 2 圍繞好球帶右側分佈） */
    #pitch-wheel {
      position: fixed;
      left: calc(50% + min(115px, 24vw));
      top: 47%;
      transform: translateY(-50%);
      display: grid;
      grid-template-columns: repeat(2, auto);
      gap: 7px;
      z-index: 18;
    }
    .p-node {
      background: rgba(15, 23, 42, 0.82);
      border: 1.5px solid rgba(255,255,255,0.38);
      border-radius: 999px;
      padding: 5px 9px;
      cursor: pointer;
      text-align: left;
      min-width: 74px;
      transition: all 0.12s;
    }
    .p-node.active {
      background: rgba(2, 132, 199, 0.92);
      border-color: #7dd3fc;
      box-shadow: 0 0 12px rgba(56,189,248,0.65);
      transform: scale(1.05);
    }
    .p-node .code { font-size: 12px; font-weight: 900; color: #fde047; }
    .p-node .spd { font-size: 10px; color: #e2e8f0; display: block; line-height: 1.1; }

    /* 右上角鑽石型壘包小地圖 */
    #diamond-map {
      position: fixed;
      top: 14px; right: 16px;
      width: 96px; height: 96px;
      background: rgba(15, 23, 42, 0.72);
      border: 1px solid rgba(255,255,255,0.22);
      border-radius: 12px;
      z-index: 20;
    }
    .diamond-rot {
      position: absolute; left: 50%; top: 54%;
      width: 50px; height: 50px;
      transform: translate(-50%, -50%) rotate(45deg);
      border: 2px solid rgba(255,255,255,0.65);
      background: rgba(34, 197, 94, 0.25);
    }
    .base {
      position: absolute; width: 11px; height: 11px;
      background: #475569; border: 1.5px solid #fff;
    }
    .base.on { background: #fde047; box-shadow: 0 0 8px #fde047; }
    .b-2 { top: -6px; left: -6px; }
    .b-1 { top: -6px; right: -6px; }
    .b-3 { bottom: -6px; left: -6px; }
    .b-h { bottom: -6px; right: -6px; background: #fff; }

    /* 左上精簡控制列 */
    #top-controls {
      position: fixed; top: 14px; left: 14px;
      display: flex; gap: 6px; flex-wrap: wrap; z-index: 20;
    }
    .mini-btn {
      background: rgba(15,23,42,0.78);
      border: 1px solid rgba(255,255,255,0.25);
      color: #fff; border-radius: 8px; padding: 6px 10px;
      font-size: 12px; font-weight: 700; cursor: pointer;
    }
    .mini-btn.go { background: #dc2626; border-color: #fca5a5; }

    /* 右下角轉播計分條 */
    #scoreboard {
      position: fixed; right: 14px; bottom: 42px;
      width: 248px;
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(255,255,255,0.22);
      border-radius: 8px;
      overflow: hidden;
      font-size: 11px;
      z-index: 22;
    }
    .sb-row {
      display: flex; justify-content: space-between; align-items: center;
      padding: 4px 8px; border-bottom: 1px solid rgba(255,255,255,0.1);
    }
    .sb-row.bat { background: rgba(220, 38, 38, 0.35); font-weight: 800; }
    .sb-row.pit { background: rgba(37, 99, 235, 0.32); }
    .sb-team {
      display: flex; justify-content: space-between; align-items: center;
      padding: 5px 8px; font-weight: 800; font-size: 12px;
    }
    .dots { display: flex; gap: 4px; }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: #334155; border: 1px solid #94a3b8; }
    .dot.on { background: #ef4444; border-color: #fca5a5; }

    /* 底部轉播字幕列 */
    #cc-bar {
      position: fixed; left: 0; right: 0; bottom: 0;
      height: 34px;
      background: rgba(0, 0, 0, 0.88);
      display: flex; align-items: center; justify-content: center;
      padding: 0 14px;
      font-size: 13px; font-weight: 700; color: #fef08a;
      letter-spacing: 0.3px;
      z-index: 25;
    }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div id="top-controls">
    <button class="mini-btn go" onclick="throwPitch()">⚾ 投球 (Space)</button>
    <button class="mini-btn" onclick="toggleSide()" id="btn-side">打者: R</button>
    <button class="mini-btn" onclick="resetHalf()">重開半局</button>
  </div>

  <!-- 鑽石型壘包小地圖 -->
  <div id="diamond-map">
    <div class="diamond-rot">
      <div class="base b-2" id="base-2"></div>
      <div class="base b-1" id="base-1"></div>
      <div class="base b-3" id="base-3"></div>
      <div class="base b-h"></div>
    </div>
  </div>

  <!-- 好球帶框線（點／拖曳決定手套暗號位置） -->
  <div id="strike-zone"></div>
  <div id="target-mitt"></div>

  <!-- 轉播風球種暗號選單 -->
  <div id="pitch-wheel">
    <button class="p-node active" data-p="4s" onclick="pickPitch('4s')"><span class="code">4SFB</span><span class="spd">95-98 mph</span></button>
    <button class="p-node" data-p="sl" onclick="pickPitch('sl')"><span class="code">SL</span><span class="spd">85-88 mph</span></button>
    <button class="p-node" data-p="cb" onclick="pickPitch('cb')"><span class="code">CB</span><span class="spd">76-80 mph</span></button>
    <button class="p-node" data-p="ch" onclick="pickPitch('ch')"><span class="code">CH</span><span class="spd">82-86 mph</span></button>
  </div>

  <!-- 右下角轉播計分條 -->
  <div id="scoreboard">
    <div class="sb-row bat"><span>BAT #7 Y. GALAN</span><span id="sb-avg">.268</span></div>
    <div class="sb-row pit"><span>P YU-MIN LIN</span><span id="sb-pc">PC: 0</span></div>
    <div class="sb-team">
      <span>AWAY (CPU)</span>
      <span id="sb-away">0</span>
    </div>
    <div class="sb-team" style="background:rgba(255,255,255,0.06)">
      <span>HOME (YOU)</span>
      <span style="display:flex;align-items:center;gap:8px;">
        <span class="dots"><span class="dot" id="out-1"></span><span class="dot" id="out-2"></span></span>
        <span id="sb-home">0</span>
        <span id="sb-count" style="color:#fde047;">0-0</span>
      </span>
    </div>
  </div>

  <div id="cc-bar">CC: 點好球帶擺手套、選球種，按「投球」開始配球對決（含三振 K / ꓘ 與四壞 BB）</div>

  <script type="importmap">
    { "imports": { "three": "https://unpkg.com/three@0.169.0/build/three.module.js" } }
  </script>
  <script type="module">
    import * as THREE from 'three';

    const wrap = document.getElementById('canvas-wrap');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#6db3e8');
    scene.fog = new THREE.Fog('#b8dcf5', 85, 250);

    const camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 350);
    camera.position.set(0.0, -3.4, 1.52);
    camera.lookAt(0.0, 18.4, 1.25);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    wrap.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight('#ffffff', '#6b4f35', 1.25));
    const sun = new THREE.DirectionalLight('#fff7ed', 1.5);
    sun.position.set(28, 55, 45);
    scene.add(sun);

    // 球場草地、紅土與白線
    const grass = new THREE.Mesh(
      new THREE.CircleGeometry(155, 48),
      new THREE.MeshStandardMaterial({ color: '#3b873e', roughness: 0.92 })
    );
    scene.add(grass);

    const dirt = new THREE.Mesh(
      new THREE.CircleGeometry(33, 48),
      new THREE.MeshStandardMaterial({ color: '#c48352', roughness: 0.95 })
    );
    dirt.position.set(0, 14, 0.01);
    scene.add(dirt);

    // 遠景岩壁／看台感
    const rockMat = new THREE.MeshStandardMaterial({ color: '#a86b4f', roughness: 0.9 });
    for (let i = -7; i <= 7; i++) {
      const h = 9 + ((i * 13 + 99) % 11);
      const mesa = new THREE.Mesh(new THREE.BoxGeometry(15, 7, h), rockMat);
      mesa.position.set(i * 15, 118 + (Math.abs(i) % 2) * 5, h / 2 - 1);
      scene.add(mesa);
    }

    // 精緻 3D 球員
    function buildPlayer(jersey, pants, helmet, isBatter = false) {
      const g = new THREE.Group();
      const jMat = new THREE.MeshStandardMaterial({ color: jersey, roughness: 0.65 });
      const pMat = new THREE.MeshStandardMaterial({ color: pants, roughness: 0.8 });
      const sMat = new THREE.MeshStandardMaterial({ color: '#e5b887', roughness: 0.72 });
      const hMat = new THREE.MeshStandardMaterial({ color: helmet, roughness: 0.4 });

      const legGeo = new THREE.CylinderGeometry(0.13, 0.1, 0.96, 10);
      legGeo.rotateX(Math.PI / 2);
      const lLeg = new THREE.Mesh(legGeo, pMat); lLeg.position.set(-0.22, 0, 0.48);
      const rLeg = new THREE.Mesh(legGeo, pMat); rLeg.position.set(0.22, 0, 0.48);

      const torso = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.42, 0.84), jMat);
      torso.position.set(0, 0, 1.34);

      const head = new THREE.Mesh(new THREE.SphereGeometry(0.24, 14, 14), sMat);
      head.position.set(0, 0, 1.98);

      const cap = new THREE.Mesh(new THREE.SphereGeometry(0.26, 14, 12), hMat);
      cap.position.set(0, -0.02, 2.02);

      const brim = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.24, 0.05), hMat);
      brim.position.set(0, 0.24, 2.0);

      g.add(lLeg, rLeg, torso, head, cap, brim);

      if (isBatter) {
        const batPivot = new THREE.Group();
        batPivot.position.set(-0.35, 0.05, 1.85);
        const bat = new THREE.Mesh(
          new THREE.CylinderGeometry(0.038, 0.058, 1.38, 10),
          new THREE.MeshStandardMaterial({ color: '#d4a373', roughness: 0.5 })
        );
        bat.rotation.z = 0.72;
        bat.position.set(-0.42, 0.18, 0.28);
        batPivot.add(bat);
        g.add(batPivot);
        g.userData.batPivot = batPivot;
      }
      return g;
    }

    const batter = buildPlayer('#6b2d3b', '#d6d3d1', '#1e293b', true);
    batter.position.set(1.22, -0.25, 0);
    scene.add(batter);

    const pitcher = buildPlayer('#f8fafc', '#1e293b', '#1e3a8a', false);
    pitcher.position.set(0, 18.44, 0.22);
    pitcher.rotation.z = Math.PI;
    scene.add(pitcher);

    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.11, 14, 14),
      new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.25 })
    );
    ball.position.set(0, 18.44, 1.7);
    scene.add(ball);

    // 落點指示環（投完後顯示實際進壘位置）
    const locRing = new THREE.Mesh(
      new THREE.RingGeometry(0.09, 0.15, 20),
      new THREE.MeshBasicMaterial({ color: '#38bdf8', side: THREE.DoubleSide })
    );
    locRing.visible = false;
    scene.add(locRing);

    const PITCH_DATA = {
      '4s': { name: '四縫線直球', mph: 96.5, dx: 0.00,  dz: 0.00,  whiff: 0.12 },
      'sl': { name: '滑球',       mph: 86.8, dx: -0.34, dz: -0.08, whiff: 0.24 },
      'cb': { name: '曲球',       mph: 78.2, dx: -0.14, dz: -0.36, whiff: 0.26 },
      'ch': { name: '變速球',     mph: 84.1, dx: -0.22, dz: -0.18, whiff: 0.20 },
    };

    // 目標座標（正規化 -1.35 ~ +1.35；[-1,1] 為好球帶內）
    let targetNormX = 0.35, targetNormY = 0.25;
    let pitchKey = '4s';
    let isRight = true;
    let balls = 0, strikes = 0, outs = 0, awayRuns = 0, homeRuns = 0, pitchCount = 0;
    let runners = [false, false, false]; // 1B, 2B, 3B

    let phase = 'idle', tPitch = 0, swingAmt = 0;
    let startPos = new THREE.Vector3(0, 18.44, 1.75);
    let endPos = new THREE.Vector3(0.25, 0, 1.15);
    let activePitch = PITCH_DATA['4s'];

    const zoneEl = document.getElementById('strike-zone');
    const mittEl = document.getElementById('target-mitt');

    function syncMittUI() {
      const rect = zoneEl.getBoundingClientRect();
      const px = rect.left + rect.width * (0.5 + targetNormX * 0.5);
      const py = rect.top + rect.height * (0.5 - targetNormY * 0.5);
      mittEl.style.left = px + 'px';
      mittEl.style.top = py + 'px';
    }

    function setTargetFromClient(clientX, clientY) {
      const rect = zoneEl.getBoundingClientRect();
      const nx = ((clientX - rect.left) / rect.width - 0.5) * 2;
      const ny = (0.5 - (clientY - rect.top) / rect.height) * 2;
      targetNormX = Math.max(-1.45, Math.min(1.45, nx));
      targetNormY = Math.max(-1.45, Math.min(1.45, ny));
      syncMittUI();
    }

    zoneEl.addEventListener('pointerdown', (e) => {
      setTargetFromClient(e.clientX, e.clientY);
    });
    window.addEventListener('resize', syncMittUI);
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
      phase = 'idle';
      locRing.visible = false;
      renderHUD();
      document.getElementById('cc-bar').textContent = 'CC: 新半局開始，重新配球！';
    };

    window.throwPitch = () => {
      if (phase !== 'idle') return;
      activePitch = PITCH_DATA[pitchKey];
      const s = isRight ? 1 : -1;
      const mph = (activePitch.mph + (Math.random() - 0.5) * 2.2).toFixed(1);

      const aimX = targetNormX * 0.56;
      const aimZ = 1.05 + targetNormY * 0.52;
      const endX = Math.max(-1.05, Math.min(1.05, aimX + activePitch.dx * s + (Math.random() - 0.5) * 0.12));
      const endZ = Math.max(0.32, Math.min(1.82, aimZ + activePitch.dz + (Math.random() - 0.5) * 0.12));

      startPos.set(0.12 * s, 18.44, 1.76);
      endPos.set(endX, 0.0, endZ);
      ball.position.copy(startPos);
      locRing.visible = false;
      tPitch = 0; swingAmt = 0; phase = 'pitching';
      pitchCount += 1;
      document.getElementById('cc-bar').textContent = `CC: ${activePitch.name} (${mph} mph) 投出！`;
    };

    function resolvePitch() {
      phase = 'idle';
      mittEl.classList.add('pop');
      setTimeout(() => mittEl.classList.remove('pop'), 150);

      locRing.position.set(endPos.x, 0.05, endPos.z);
      locRing.visible = true;

      const inZone = Math.abs(endPos.x) <= 0.52 && endPos.z >= 0.56 && endPos.z <= 1.54;
      const isMeatball = Math.abs(endPos.x) < 0.25 && endPos.z > 0.92 && endPos.z < 1.25 && pitchKey === '4s';
      const swingProb = inZone ? (isMeatball ? 0.88 : 0.68) : 0.28;
      const swings = Math.random() < swingProb;

      if (!swings) {
        if (inZone) {
          strikes += 1;
          if (strikes >= 3) {
            outs += 1; balls = strikes = 0; runners = [false, false, false];
            document.getElementById('cc-bar').textContent = 'CC: ꓘ！站著不動的三振出局，漂亮的邊角球！';
          } else {
            document.getElementById('cc-bar').textContent = `CC: 好球進壘 (${balls}-${strikes})，主審拉弓！`;
          }
        } else {
          balls += 1;
          if (balls >= 4) {
            balls = strikes = 0;
            advanceWalk();
            document.getElementById('cc-bar').textContent = 'CC: 四壞保送 (BB)！打者站上一壘。';
          } else {
            document.getElementById('cc-bar').textContent = `CC: 壞球，打者沒出棒 (${balls}-${strikes})。`;
          }
        }
      } else {
        swingAmt = 1.0;
        const whiffChance = (inZone ? 0.14 : 0.45) + activePitch.whiff;
        if (Math.random() < whiffChance) {
          strikes += 1;
          if (strikes >= 3) {
            outs += 1; balls = strikes = 0; runners = [false, false, false];
            document.getElementById('cc-bar').textContent = `CC: 揮空三振 (K)！${activePitch.name} 徹底壓制！`;
          } else {
            document.getElementById('cc-bar').textContent = `CC: 揮空好球 (${balls}-${strikes})！`;
          }
        } else if (isMeatball && Math.random() < 0.55) {
          advanceHit(4);
          balls = strikes = 0;
          document.getElementById('cc-bar').textContent = 'CC: 失投紅中被扛出全壘打牆！';
        } else if (Math.random() < 0.35) {
          advanceHit(1);
          balls = strikes = 0;
          document.getElementById('cc-bar').textContent = 'CC: 穿越安打，跑者推進！';
        } else {
          outs += 1; balls = strikes = 0;
          document.getElementById('cc-bar').textContent = 'CC: 內野滾地／飛球出局！';
        }
      }

      if (outs >= 3) {
        outs = 0; balls = strikes = 0; runners = [false, false, false];
        document.getElementById('cc-bar').textContent = `CC: 三出局攻守交換！本半局失分 ${homeRuns}。`;
      }
      renderHUD();
    }

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);

      if (phase === 'pitching') {
        tPitch += dt * (activePitch.mph / 86) * 1.15;
        const u = Math.min(tPitch, 1);
        ball.position.lerpVectors(startPos, endPos, u);
        ball.position.z += Math.sin(u * Math.PI) * 0.14;
        if (u > 0.72 && batter.userData.batPivot) {
          batter.userData.batPivot.rotation.z = -(u - 0.72) * 3.6;
        }
        if (tPitch >= 1) resolvePitch();
      } else if (swingAmt > 0 && batter.userData.batPivot) {
        swingAmt = Math.max(0, swingAmt - dt * 2.4);
        batter.userData.batPivot.rotation.z = -swingAmt * 1.25;
      } else if (batter.userData.batPivot) {
        batter.userData.batPivot.rotation.z = 0;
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
"""

components.html(GAME_HTML, height=660, scrolling=False)
