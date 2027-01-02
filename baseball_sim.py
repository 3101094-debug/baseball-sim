import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="第一人稱捕手配球 3D", page_icon="🧤", layout="wide")

# 把頂部留白縮小，讓遊戲畫面盡量滿版
st.markdown(
    """
    <style>
        .block-container { padding-top: 0.5rem; padding-bottom: 0.5rem; padding-left: 0.5rem; padding-right: 0.5rem; max-width: 100%; }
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
      background: #4fa3e3;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans TC", sans-serif;
      color: #fff;
    }
    #canvas-wrap { position: fixed; inset: 0; }

    /* 頂部狀態列 */
    .hud-top {
      position: fixed; top: 10px; left: 10px; right: 10px;
      display: flex; justify-content: space-between; align-items: center;
      pointer-events: none; z-index: 20; gap: 8px;
    }
    .panel {
      background: rgba(15, 23, 42, 0.72);
      backdrop-filter: blur(6px);
      border: 1px solid rgba(255,255,255,0.22);
      border-radius: 12px;
      padding: 6px 12px;
      display: flex; gap: 12px; font-size: 12px; font-weight: 700;
      pointer-events: auto;
    }
    .panel strong { display: block; font-size: 16px; color: #fde047; line-height: 1.1; }
    .msg-banner {
      position: fixed; top: 62px; left: 50%; transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.82);
      border: 1px solid rgba(250, 204, 21, 0.65);
      border-radius: 999px;
      padding: 6px 16px;
      font-size: 13px; font-weight: 800; color: #fef08a;
      white-space: nowrap; z-index: 20;
    }

    /* 懸浮在好球帶中央的透明九宮格 */
    .zone-grid {
      position: fixed;
      left: 47%;
      top: 47%;
      transform: translate(-50%, -50%);
      width: min(210px, 46vw);
      height: min(210px, 46vw);
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      grid-template-rows: repeat(3, 1fr);
      gap: 3px;
      border: 2.5px solid rgba(255, 255, 255, 0.85);
      border-radius: 8px;
      padding: 3px;
      background: rgba(255, 255, 255, 0.04);
      box-shadow: 0 0 18px rgba(0,0,0,0.25);
      z-index: 15;
    }
    .zone-cell {
      border: 1px dashed rgba(255,255,255,0.55);
      border-radius: 5px;
      background: rgba(15, 23, 42, 0.14);
      color: rgba(255,255,255,0.92);
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      transition: all 0.12s;
    }
    .zone-cell.selected {
      background: rgba(34, 197, 94, 0.42);
      border: 2px solid #4ade80;
      box-shadow: inset 0 0 10px rgba(74, 222, 128, 0.7);
    }

    /* 第一人稱前景：大大的橘紅色捕手手套 */
    #catcher-mitt {
      position: fixed;
      width: min(175px, 38vw);
      height: min(160px, 35vw);
      left: 34%;
      top: 66%;
      transform: translate(-50%, -50%) rotate(-8deg);
      pointer-events: none;
      z-index: 18;
      transition: left 0.18s ease-out, top 0.18s ease-out, transform 0.12s ease-out;
      filter: drop-shadow(0 12px 18px rgba(0,0,0,0.45));
    }
    #catcher-mitt.catch-pop {
      transform: translate(-50%, -50%) rotate(-2deg) scale(1.12);
    }

    /* 底部操作列 */
    .controls {
      position: fixed; left: 10px; right: 10px; bottom: 10px;
      background: rgba(15, 23, 42, 0.84);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255,255,255,0.18);
      border-radius: 14px;
      padding: 8px;
      display: flex; flex-direction: column; gap: 6px;
      z-index: 25;
    }
    .row-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 5px; }
    .row-3 { display: grid; grid-template-columns: 1fr 1.8fr 1fr; gap: 6px; }
    button.ctrl {
      border: 1px solid rgba(255,255,255,0.2);
      border-radius: 9px;
      padding: 8px 4px;
      background: rgba(51, 65, 85, 0.92);
      color: #fff; font-size: 12px; font-weight: 700;
      cursor: pointer;
    }
    button.ctrl.active { background: #0284c7; border-color: #7dd3fc; }
    button.throw-btn {
      background: #ea580c; border-color: #fdba74;
      font-size: 15px; padding: 10px 6px;
    }
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>

  <div class="hud-top">
    <div class="panel">
      <span>球數<strong id="hud-count">0-0</strong></span>
      <span>出局<strong id="hud-out">0</strong></span>
      <span>失分<strong id="hud-runs">0</strong></span>
      <span>壓制率<strong id="hud-rate">0%</strong></span>
    </div>
    <div class="panel">
      <button class="ctrl" onclick="toggleSide()" id="btn-side">右打</button>
      <button class="ctrl" onclick="resetGame()">重開</button>
    </div>
  </div>

  <div class="msg-banner" id="msg">點九宮格擺手套 → 選球種 → 暗號投出</div>

  <!-- 九宮格直接浮在畫面中央好球帶 -->
  <div class="zone-grid" id="zone-grid"></div>

  <!-- 第一人稱橘紅色捕手手套（SVG 立體皮革縫線） -->
  <svg id="catcher-mitt" viewBox="0 0 220 200">
    <defs>
      <radialGradient id="leather" cx="45%" cy="40%" r="65%">
        <stop offset="0%" stop-color="#f07c3c"/>
        <stop offset="65%" stop-color="#c9511a"/>
        <stop offset="100%" stop-color="#7c2d12"/>
      </radialGradient>
    </defs>
    <!-- 外框手套掌型 -->
    <path d="M35,165 C15,130 18,75 48,42 C72,18 118,12 152,28 C186,44 202,88 192,130 C184,162 152,188 106,190 C70,191 48,182 35,165 Z"
          fill="url(#leather)" stroke="#5b1e08" stroke-width="5"/>
    <!-- 內圈捕球袋凹陷 -->
    <ellipse cx="105" cy="105" rx="46" ry="42" fill="#8c3110" opacity="0.55"/>
    <ellipse cx="108" cy="102" rx="34" ry="30" fill="#6b2209" opacity="0.45"/>
    <!-- 皮革縫線 -->
    <path d="M44,82 C62,48 110,32 152,48" fill="none" stroke="#f59e0b" stroke-width="3" stroke-dasharray="6,6"/>
    <path d="M168,68 C178,100 172,136 146,162" fill="none" stroke="#451a03" stroke-width="3.5" stroke-dasharray="5,5"/>
    <path d="M62,146 C92,162 132,160 156,138" fill="none" stroke="#f59e0b" stroke-width="2.5" stroke-dasharray="4,5"/>
    <!-- 手腕護套 -->
    <rect x="30" y="160" width="90" height="28" rx="10" transform="rotate(-12 75 174)" fill="#111827" stroke="#374151" stroke-width="2"/>
    <text x="76" y="179" font-size="12" font-weight="900" fill="#fde047" text-anchor="middle" transform="rotate(-12 75 174)">CATCHER</text>
  </svg>

  <div class="controls">
    <div class="row-4" id="pitch-row">
      <button class="ctrl active" data-p="4s" onclick="setPitch('4s')">四縫線 152</button>
      <button class="ctrl" data-p="sl" onclick="setPitch('sl')">滑球 138</button>
      <button class="ctrl" data-p="cu" onclick="setPitch('cu')">曲球 124</button>
      <button class="ctrl" data-p="ch" onclick="setPitch('ch')">變速 134</button>
    </div>
    <div class="row-3">
      <button class="ctrl" onclick="setPitch('4s')">內角速球</button>
      <button class="ctrl throw-btn" onclick="throwPitch()">⚾ 暗號投出</button>
      <button class="ctrl" onclick="setPitch('sl')">外角滑球</button>
    </div>
  </div>

  <script type="importmap">
    { "imports": { "three": "https://unpkg.com/three@0.169.0/build/three.module.js" } }
  </script>
  <script type="module">
    import * as THREE from 'three';

    const wrap = document.getElementById('canvas-wrap');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#5ba4e5');
    scene.fog = new THREE.Fog('#9fd0f5', 70, 210);

    const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.1, 300);
    // 低角度捕手第一人稱（往本壘與投手丘看）
    camera.position.set(0.0, -3.1, 1.18);
    camera.lookAt(0.0, 18.4, 1.12);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    wrap.appendChild(renderer.domElement);

    scene.add(new THREE.HemisphereLight('#ffffff', '#8c6239', 1.25));
    const sun = new THREE.DirectionalLight('#fffbeb', 1.35);
    sun.position.set(22, 40, 35);
    scene.add(sun);

    // 內野紅土（前景大片紅土）+ 遠方綠草皮
    const dirt = new THREE.Mesh(
      new THREE.CircleGeometry(36, 48),
      new THREE.MeshStandardMaterial({ color: '#c48352', roughness: 0.96 })
    );
    dirt.position.set(0, 12, 0);
    scene.add(dirt);

    const grass = new THREE.Mesh(
      new THREE.RingGeometry(24, 160, 48),
      new THREE.MeshStandardMaterial({ color: '#3b8c3b', roughness: 0.92, side: THREE.DoubleSide })
    );
    grass.position.set(0, 18, 0.01);
    scene.add(grass);

    // 本壘板
    const plate = new THREE.Mesh(
      new THREE.BoxGeometry(0.45, 0.45, 0.03),
      new THREE.MeshStandardMaterial({ color: '#ffffff' })
    );
    plate.position.set(0, 0, 0.02);
    scene.add(plate);

    // 遠方簡易城市天際線 + 樹木（增加真實球場感）
    const bldgMat = new THREE.MeshStandardMaterial({ color: '#cbd5e1', roughness: 0.8 });
    const bldgMat2 = new THREE.MeshStandardMaterial({ color: '#94a3b8', roughness: 0.85 });
    for (let i = -8; i <= 8; i++) {
      const h = 4 + (Math.abs(i * 7) % 10);
      const w = 3.5 + (Math.abs(i * 3) % 4);
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, 3, h), i % 2 === 0 ? bldgMat : bldgMat2);
      b.position.set(i * 9.5, 92 + (Math.abs(i) % 3) * 5, h / 2);
      scene.add(b);
    }

    // 精緻 3D 球員（打者近景 + 投手遠景）
    function makePlayer(jerseyHex, pantsHex, capHex, isBatter = false) {
      const g = new THREE.Group();
      const jMat = new THREE.MeshStandardMaterial({ color: jerseyHex, roughness: 0.6 });
      const pMat = new THREE.MeshStandardMaterial({ color: pantsHex, roughness: 0.75 });
      const sMat = new THREE.MeshStandardMaterial({ color: '#f1c27d', roughness: 0.7 });
      const cMat = new THREE.MeshStandardMaterial({ color: capHex, roughness: 0.45 });

      const legGeo = new THREE.CylinderGeometry(0.12, 0.09, 0.92, 10);
      legGeo.rotateX(Math.PI / 2);
      const lLeg = new THREE.Mesh(legGeo, pMat); lLeg.position.set(-0.20, 0, 0.46);
      const rLeg = new THREE.Mesh(legGeo, pMat); rLeg.position.set(0.22, -0.06, 0.46);
      if (isBatter) { lLeg.rotation.x = 0.18; rLeg.rotation.x = -0.18; }

      const torso = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.36, 0.78), jMat);
      torso.position.set(0, 0, 1.28);

      const head = new THREE.Mesh(new THREE.SphereGeometry(0.22, 14, 14), sMat);
      head.position.set(0, 0, 1.90);

      const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.245, 14, 12), cMat);
      helmet.position.set(0, -0.02, 1.94);

      const brim = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.24, 0.05), cMat);
      brim.position.set(0, 0.22, 1.92);

      g.add(lLeg, rLeg, torso, head, helmet, brim);

      if (isBatter) {
        const batPivot = new THREE.Group();
        batPivot.position.set(-0.34, 0.10, 1.44);
        const bat = new THREE.Mesh(
          new THREE.CylinderGeometry(0.035, 0.055, 1.38, 10),
          new THREE.MeshStandardMaterial({ color: '#d4a373', roughness: 0.5 })
        );
        bat.rotation.z = Math.PI / 2;
        bat.position.set(-0.62, 0.18, 0.12);
        batPivot.add(bat);
        g.add(batPivot);
        g.userData.batPivot = batPivot;
      }
      return g;
    }

    const batter = makePlayer('#1d4ed8', '#d1d5db', '#111827', true);
    batter.position.set(1.12, -0.25, 0); // 站在右側（像你給的參考圖一樣！）
    scene.add(batter);

    const pitcher = makePlayer('#f8fafc', '#1e293b', '#1e3a8a', false);
    pitcher.position.set(0, 18.44, 0.18);
    pitcher.rotation.z = Math.PI;
    scene.add(pitcher);

    // 棒球 + 軌跡
    const ball = new THREE.Mesh(
      new THREE.SphereGeometry(0.11, 14, 14),
      new THREE.MeshStandardMaterial({ color: '#fff7ed', roughness: 0.3 })
    );
    ball.position.set(0, 18.44, 1.65);
    scene.add(ball);

    const ZONES = [
      { label: '高內', x: -0.42, z: 1.44, gx: 36, gy: 36 },
      { label: '高中', x: 0.00,  z: 1.44, gx: 47, gy: 36 },
      { label: '高外', x: 0.42,  z: 1.44, gx: 58, gy: 36 },
      { label: '中內', x: -0.42, z: 1.06, gx: 36, gy: 47 },
      { label: '紅中', x: 0.00,  z: 1.06, gx: 47, gy: 47 },
      { label: '中外', x: 0.42,  z: 1.06, gx: 58, gy: 47 },
      { label: '低內', x: -0.42, z: 0.68, gx: 36, gy: 58 },
      { label: '低中', x: 0.00,  z: 0.68, gx: 47, gy: 58 },
      { label: '低外', x: 0.42,  z: 0.68, gx: 58, gy: 58 },
    ];

    const SPECS = {
      '4s': { name: '四縫線直球', velo: 152, dx: 0.0,   dz: 0.0,   whiff: 0.08 },
      'sl': { name: '滑球',       velo: 138, dx: -0.32, dz: -0.08, whiff: 0.20 },
      'cu': { name: '曲球',       velo: 124, dx: -0.10, dz: -0.32, whiff: 0.22 },
      'ch': { name: '變速球',     velo: 134, dx: -0.20, dz: -0.16, whiff: 0.16 },
    };

    let zoneIdx = 8;
    let pitchKey = '4s';
    let isRight = true;
    let balls = 0, strikes = 0, outs = 0, runs = 0, thrown = 0, whiffs = 0;
    let phase = 'idle', tPitch = 0, swingAmt = 0;
    let startPos = new THREE.Vector3(0, 18.44, 1.7);
    let endPos = new THREE.Vector3(0.42, -0.1, 0.68);
    let lastVelo = 152;

    const mitt = document.getElementById('catcher-mitt');
    const grid = document.getElementById('zone-grid');

    ZONES.forEach((z, idx) => {
      const el = document.createElement('button');
      el.className = 'zone-cell' + (idx === zoneIdx ? ' selected' : '');
      el.textContent = z.label;
      el.onclick = () => {
        zoneIdx = idx;
        document.querySelectorAll('.zone-cell').forEach((c, i) => c.classList.toggle('selected', i === idx));
        moveMitt(idx);
      };
      grid.appendChild(el);
    });

    function moveMitt(idx) {
      const z = ZONES[idx];
      // 手套跟著點位微移到對應方向
      mitt.style.left = (z.gx - 8) + '%';
      mitt.style.top = (z.gy + 16) + '%';
    }
    moveMitt(zoneIdx);

    window.setPitch = (p) => {
      pitchKey = p;
      document.querySelectorAll('#pitch-row .ctrl').forEach(b => b.classList.toggle('active', b.dataset.p === p));
    };

    window.toggleSide = () => {
      isRight = !isRight;
      batter.position.x = isRight ? 1.12 : -1.12;
      batter.scale.x = isRight ? 1 : -1;
      document.getElementById('btn-side').textContent = isRight ? '右打' : '左打';
    };

    window.resetGame = () => {
      balls = strikes = outs = runs = thrown = whiffs = 0;
      phase = 'idle';
      updateHud();
      document.getElementById('msg').textContent = '新半局開始！點九宮格擺手套';
    };

    function updateHud() {
      document.getElementById('hud-count').textContent = `${balls}-${strikes}`;
      document.getElementById('hud-out').textContent = outs;
      document.getElementById('hud-runs').textContent = runs;
      document.getElementById('hud-rate').textContent = thrown ? `${Math.round((whiffs / thrown) * 100)}%` : '0%';
    }

    window.throwPitch = () => {
      if (phase !== 'idle') return;
      const spec = SPECS[pitchKey];
      const z = ZONES[zoneIdx];
      const s = isRight ? 1 : -1;
      lastVelo = Math.round(spec.velo + (Math.random() - 0.5) * 4);
      startPos.set(0.1 * s, 18.44, 1.72);
      endPos.set(
        THREE.MathUtils.clamp(z.x + spec.dx * s + (Math.random() - 0.5) * 0.12, -0.85, 0.85),
        -0.1,
        THREE.MathUtils.clamp(z.z + spec.dz + (Math.random() - 0.5) * 0.12, 0.35, 1.75)
      );
      ball.position.copy(startPos);
      tPitch = 0; swingAmt = 0; phase = 'pitching'; thrown += 1;
      document.getElementById('msg').textContent = `${spec.name} ${lastVelo} km/h 投出！`;
    };

    function finishPitch() {
      phase = 'idle';
      mitt.classList.add('catch-pop');
      setTimeout(() => mitt.classList.remove('catch-pop'), 160);

      const spec = SPECS[pitchKey];
      const isHot = (zoneIdx === 4 || zoneIdx === 1) && pitchKey === '4s';
      const swings = Math.random() < (isHot ? 0.85 : 0.55);

      if (!swings) {
        const inZone = Math.abs(endPos.x) <= 0.50 && endPos.z >= 0.54 && endPos.z <= 1.56;
        if (inZone) { strikes++; whiffs++; document.getElementById('msg').textContent = '👀 好球進壘！捕手接殺'; }
        else { balls++; document.getElementById('msg').textContent = '壞球！打者選掉了'; }
      } else {
        swingAmt = 1.0;
        const whiffProb = (isHot ? 0.10 : 0.25) + spec.whiff;
        if (Math.random() < whiffProb) {
          strikes++; whiffs++;
          document.getElementById('msg').textContent = '💨 揮空！配球成功！';
        } else if (isHot && Math.random() < 0.55) {
          runs++; balls = strikes = 0;
          document.getElementById('msg').textContent = '💥 紅中直球被扛出安打/全壘打！';
        } else {
          outs++; whiffs++; balls = strikes = 0;
          document.getElementById('msg').textContent = '🧤 打者擊成滾地/飛球出局！';
        }
      }

      if (strikes >= 3) { outs++; balls = strikes = 0; document.getElementById('msg').textContent = '🔥 三振出局 (K)！'; }
      else if (balls >= 4) { balls = strikes = 0; document.getElementById('msg').textContent = '四壞保送 (BB)'; }
      if (outs >= 3) { outs = 0; balls = strikes = 0; document.getElementById('msg').textContent = `半局結束！本局失 ${runs} 分`; }
      updateHud();
    }

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);

      if (phase === 'pitching') {
        tPitch += dt * (lastVelo / 140) * 1.15;
        const u = Math.min(tPitch, 1);
        ball.position.lerpVectors(startPos, endPos, u);
        ball.position.z += Math.sin(u * Math.PI) * 0.15;
        if (u > 0.72 && batter.userData.batPivot) {
          batter.userData.batPivot.rotation.z = -(u - 0.72) * 3.8;
        }
        if (tPitch >= 1) finishPitch();
      } else if (swingAmt > 0 && batter.userData.batPivot) {
        swingAmt = Math.max(0, swingAmt - dt * 2.5);
        batter.userData.batPivot.rotation.z = -swingAmt * 1.3;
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

components.html(GAME_HTML, height=640, scrolling=False)
