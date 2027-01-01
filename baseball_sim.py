import streamlit as st
import streamlit.components.v1 as components
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="棒球擊球 3D 物理模擬器", page_icon="⚾", layout="wide")

components.html(
    """
    <script>
        try {
            var head = window.parent.document.getElementsByTagName('head')[0];
            if (head && !window.parent.document.querySelector('meta[name="google-site-verification"]')) {
                var meta = window.parent.document.createElement('meta');
                meta.name = "google-site-verification";
                meta.content = "edMsPWE-E466XjcPHQmjCt0Ly-UuNYHwr98KCB2b-_c";
                head.appendChild(meta);
            }
        } catch (e) {}
    </script>
    """,
    height=0,
)

st.title("⚾ 棒球擊球 3D 物理模擬器 (打者操控＋自由縮放版)")

STADIUMS = {
    "標準通用球場 (100m / 122m / 100m)": {
        "lf": 100.0, "cf": 122.0, "rf": 100.0,
        "lf_h": 3.0, "cf_h": 3.0, "rf_h": 3.0, "alt": 0,
        "wall_color": "#1D3557",
        "desc": "標準國際賽規格，左右對稱，全壘打牆高 3.0 公尺。"
    },
    "🇹🇼 台北大巨蛋 Taipei Dome": {
        "lf": 102.0, "cf": 122.0, "rf": 102.0,
        "lf_h": 3.5, "cf_h": 3.5, "rf_h": 3.5, "alt": 10,
        "wall_color": "#003049",
        "desc": "台灣首座室內巨蛋，全壘打牆高 3.5 公尺，無風雨干擾。"
    },
    "🇹🇼 台中洲際棒球場": {
        "lf": 99.0, "cf": 122.0, "rf": 99.0,
        "lf_h": 3.6, "cf_h": 3.6, "rf_h": 3.6, "alt": 60,
        "wall_color": "#023E8A",
        "desc": "台灣職棒與國際賽重要場地，全壘打牆高 3.6 公尺。"
    },
    "🇹🇼 高雄澄清湖棒球場": {
        "lf": 100.0, "cf": 122.0, "rf": 100.0,
        "lf_h": 3.5, "cf_h": 3.5, "rf_h": 3.5, "alt": 20,
        "wall_color": "#1B4332",
        "desc": "南台灣指標性球場，左右外野 100 公尺，牆高 3.5 公尺。"
    },
    "🇺🇸 波士頓芬威球場 (綠色怪物)": {
        "lf": 94.5, "cf": 118.9, "rf": 92.0,
        "lf_h": 11.3, "cf_h": 5.2, "rf_h": 1.5, "alt": 6,
        "wall_color": "#2D6A4F",
        "desc": "左外野僅 94.5m 但有高達 11.3m 的「綠色怪物」高牆；右外野標竿僅 92m 牆高 1.5m！"
    },
    "🇺🇸 紐約洋基球場 (左打者天堂)": {
        "lf": 97.0, "cf": 124.4, "rf": 95.7,
        "lf_h": 2.4, "cf_h": 2.4, "rf_h": 2.4, "alt": 15,
        "wall_color": "#14213D",
        "desc": "右外野僅 95.7 公尺且圍牆低矮 (2.4m)，非常容易出現拉打全壘打。"
    }
}

CAMERA_PRESETS = {
    "打擊者第一人稱視角": {
        "eye": (-0.04, -0.34, 0.14),
        "center": (0.0, 0.35, 0.04),
    },
    "捕手後方視角": {
        "eye": (0.0, -0.42, 0.16),
        "center": (0.0, 0.35, 0.04),
    },
    "全景轉播視角": {
        "eye": (0.0, -1.45, 0.72),
        "center": (0.0, 0.22, 0.02),
    },
    "高空俯瞰視角": {
        "eye": (0.0, -0.18, 2.15),
        "center": (0.0, 0.22, 0.0),
    },
}

if "history" not in st.session_state:
    st.session_state.history = []
if "cam_reset_nonce" not in st.session_state:
    st.session_state.cam_reset_nonce = 0

with st.sidebar:
    st.header("🕹️ 操控打者")
    batter_side = st.radio("打擊慣用", ["右打 (R)", "左打 (L)"], horizontal=True)
    stance_offset = st.slider("站位前後微調 (m)", -0.8, 0.8, 0.0, 0.1)
    swing_timing = st.select_slider("揮棒時機", options=["太早", "偏早", "準時", "偏慢", "太慢"], value="準時")
    swing_approach = st.selectbox("揮棒策略", ["正常擊球", "全力拉打", "反方向推打", "高飛球追求"])

    st.header("🎥 視角與縮放")
    camera_mode = st.selectbox("快速視角", list(CAMERA_PRESETS.keys()), index=0)
    preset = dict(
        eye=tuple(CAMERA_PRESETS[camera_mode]["eye"]),
        center=tuple(CAMERA_PRESETS[camera_mode]["center"]),
    )
    if camera_mode == "打擊者第一人稱視角":
        side_eye_x = -0.04 if batter_side.startswith("右") else 0.04
        preset["eye"] = (side_eye_x, -0.34, 0.14)

    rk = st.session_state.cam_reset_nonce
    cam_zoom = st.slider("縮放倍率（越大越近）", 0.4, 2.5, 1.0, 0.05, key=f"zoom_{rk}")

    if st.button("🔄 重設鏡頭"):
        st.session_state.cam_reset_nonce += 1
        st.rerun()

    pitch_speed_kmh = st.slider("投手球速 (km/h)", 110, 165, 148, 1)
    pitch_type = st.selectbox("球種軌跡", ["四縫線直球", "曲球 (下墜)", "滑球 (外角橫移)"])

    st.header("🏟️ 0. 選擇比賽球場")
    selected_stadium_name = st.selectbox("選擇球場", list(STADIUMS.keys()))
    stadium = STADIUMS[selected_stadium_name]
    st.info(stadium["desc"])

    st.header("🏏 1. 擊球基準條件")
    exit_velo_kmh = st.slider("擊球初速 (km/h)", 80, 195, 168, 1)
    launch_angle = st.slider("仰角 Launch Angle (°)", -15, 65, 29, 1)
    spray_angle = st.slider("噴射角 Spray Angle (°) [負左/正右]", -55, 55, -18, 1)

    st.header("🌀 2. 球體自轉 (Spin)")
    backspin = st.slider("下旋/上旋 RPM [正下旋/負上旋]", -2500, 4000, 2200, 100)
    sidespin = st.slider("側旋 RPM [正右曲/負左曲]", -2500, 2500, 0, 100)

    st.header("🌍 3. 球場環境與顯示")
    altitude = st.slider("球場海拔 (公尺)", 0, 1650, stadium["alt"], 10)
    temp_c = st.slider("氣溫 (°C)", 5, 40, 25, 1)
    show_players = st.checkbox("顯示場上球員 (打/投/捕/內外野)", value=True)
    show_crowd = st.checkbox("顯示看台觀眾", value=True)
    show_ground_shield = st.checkbox("實心透明地板（防地底遮罩）", value=True)
    show_legend = st.checkbox("顯示圖例", value=False)
    enable_animation = st.checkbox("啟用投球＋揮棒動畫影格", value=True)


def apply_batter_controls(v0_kmh, la_deg, sa_deg, side, timing, approach):
    is_right = side.startswith("右")
    timing_sa = {"太早": -24.0, "偏早": -10.0, "準時": 0.0, "偏慢": 10.0, "太慢": 24.0}[timing]
    timing_ev = {"太早": -14.0, "偏早": -4.0, "準時": 3.0, "偏慢": -5.0, "太慢": -16.0}[timing]
    timing_la = {"太早": 4.0, "偏早": 1.0, "準時": 0.0, "偏慢": -3.0, "太慢": -8.0}[timing]

    # 右打拉打為負角、左打拉打為正角
    directed_sa = sa_deg + (timing_sa if is_right else -timing_sa)

    if approach == "全力拉打":
        ev_mod, la_mod, sa_mod = 6.0, 2.0, (-12.0 if is_right else 12.0)
    elif approach == "反方向推打":
        ev_mod, la_mod, sa_mod = -4.0, -2.0, (14.0 if is_right else -14.0)
    elif approach == "高飛球追求":
        ev_mod, la_mod, sa_mod = 2.0, 8.0, 0.0
    else:
        ev_mod, la_mod, sa_mod = 0.0, 0.0, 0.0

    eff_ev = float(np.clip(v0_kmh + timing_ev + ev_mod, 70, 205))
    eff_la = float(np.clip(la_deg + timing_la + la_mod, -20, 70))
    eff_sa = float(np.clip(directed_sa + sa_mod, -60, 60))
    return eff_ev, eff_la, eff_sa


def get_wall_info(angle_deg, std):
    ang = abs(angle_deg)
    if ang > 45:
        return 0.0, 0.0
    ratio = (45.0 - ang) / 45.0
    if angle_deg <= 0:
        dist = std["lf"] + (std["cf"] - std["lf"]) * (ratio ** 1.3)
        height = std["lf_h"] + (std["cf_h"] - std["lf_h"]) * ratio
    else:
        dist = std["rf"] + (std["cf"] - std["rf"]) * (ratio ** 1.3)
        height = std["rf_h"] + (std["cf_h"] - std["rf_h"]) * ratio
    return dist, height


def simulate_pitch(ptype, n_steps=14):
    t = np.linspace(0.0, 1.0, n_steps)
    y = 18.44 * (1.0 - t)
    if ptype == "曲球 (下墜)":
        x = 0.25 * (t ** 2)
        z = 1.85 - 0.85 * t
    elif ptype == "滑球 (外角橫移)":
        x = 0.1 + 0.75 * (t ** 2)
        z = 1.80 - 0.80 * t
    else:
        x = np.linspace(0.15, 0.0, n_steps)
        z = 1.85 - 0.85 * t
    x[-1], y[-1], z[-1] = 0.0, 0.0, 1.0
    return np.column_stack([x, y, z])


def get_bat_segment(swing_progress, side, y_offset=0.0):
    is_right = side.startswith("右")
    pivot_x = -1.05 if is_right else 1.05
    pivot = np.array([pivot_x, y_offset, 1.05])
    if is_right:
        ang = np.radians(-115.0 + 180.0 * swing_progress)
    else:
        ang = np.radians(-65.0 - 180.0 * swing_progress)
    bat_len = 1.65
    tip = pivot + np.array([
        bat_len * np.cos(ang),
        bat_len * np.sin(ang),
        0.18 - 0.25 * np.sin(swing_progress * np.pi),
    ])
    return [pivot[0], tip[0]], [pivot[1], tip[1]], [pivot[2], tip[2]]


def simulate_baseball(v0_kmh, la_deg, sa_deg, backspin_rpm, sidespin_rpm, alt_m, temp_deg, std):
    v0 = v0_kmh / 3.6
    la = np.radians(la_deg)
    sa = np.radians(sa_deg)

    rho0 = 1.225
    rho = rho0 * np.exp(-alt_m / 8500.0) * (288.15 / (temp_deg + 273.15))

    m, r = 0.145, 0.0366
    area = np.pi * r**2
    g = 9.81

    vx = v0 * np.cos(la) * np.sin(sa)
    vy = v0 * np.cos(la) * np.cos(sa)
    vz = v0 * np.sin(la)

    pos = np.array([0.0, 0.0, 1.0])
    vel = np.array([vx, vy, vz])

    wx = -(backspin_rpm * 2 * np.pi / 60.0) * np.cos(sa)
    wy = (backspin_rpm * 2 * np.pi / 60.0) * np.sin(sa)
    wz = -(sidespin_rpm * 2 * np.pi / 60.0)
    omega = np.array([wx, wy, wz])

    dt = 0.01
    trajectory = [pos.copy()]
    bounced = False
    landing_pos = None
    max_height = pos[2]
    hit_result = ""
    wall_hit_flag = False
    wall_d = 100.0

    for _ in range(3000):
        speed = np.linalg.norm(vel)
        if speed < 0.5 and bounced:
            break

        cd = 0.30
        drag_force = -0.5 * rho * area * cd * speed * vel

        omega_mag = np.linalg.norm(omega)
        if omega_mag > 0 and speed > 0:
            spin_factor = (r * omega_mag) / speed
            cl = min(0.32, 1.5 * spin_factor)
            magnus_dir = np.cross(omega, vel)
            magnus_norm = np.linalg.norm(magnus_dir)
            magnus_force = (
                0.5 * rho * area * cl * (speed**2) * (magnus_dir / magnus_norm)
                if magnus_norm > 0 else np.zeros(3)
            )
        else:
            magnus_force = np.zeros(3)

        gravity_force = np.array([0.0, 0.0, -m * g])
        acc = (drag_force + magnus_force + gravity_force) / m

        vel += acc * dt
        pos += vel * dt

        if pos[2] > max_height:
            max_height = pos[2]

        curr_dist = np.hypot(pos[0], pos[1])
        curr_angle = np.degrees(np.arctan2(pos[0], pos[1])) if pos[1] > 0 else (90.0 if pos[0] > 0 else -90.0)

        if not wall_hit_flag and abs(curr_angle) <= 45.0:
            wall_d, wall_h = get_wall_info(curr_angle, std)
            if curr_dist >= wall_d:
                wall_hit_flag = True
                if not bounced and pos[2] > wall_h:
                    hit_result = "全壘打 (HR) 🚀"
                    landing_pos = pos.copy()
                elif not bounced and pos[2] <= wall_h:
                    vel[0] *= -0.35
                    vel[1] *= -0.35
                    vel[2] *= 0.5
                    rad = np.radians(curr_angle)
                    pos[0] = (wall_d - 0.2) * np.sin(rad)
                    pos[1] = (wall_d - 0.2) * np.cos(rad)
                    hit_result = "擊中全壘打牆 💥"

        if pos[2] <= 0:
            pos[2] = 0
            if not bounced:
                bounced = True
                landing_pos = pos.copy()
                if abs(curr_angle) > 45.0:
                    hit_result = "界外球 ❌"
                elif hit_result == "":
                    hit_result = "場內安打/接殺 ⚾"
            vel[2] = -vel[2] * 0.45
            vel[0] *= 0.65
            vel[1] *= 0.65

        trajectory.append(pos.copy())
        if hit_result.startswith("全壘打") and curr_dist > wall_d + 22:
            break

    traj = np.array(trajectory)
    if landing_pos is None:
        landing_pos = traj[-1]

    flight_dist = np.hypot(landing_pos[0], landing_pos[1])
    final_dist = np.hypot(traj[-1][0], traj[-1][1])
    return traj, landing_pos, flight_dist, final_dist, max_height, hit_result


def add_player_group(fig, players, body_color, group_name):
    xs = [p["x"] for p in players]
    ys = [p["y"] for p in players]
    zs = [p["z"] for p in players]
    names = [p["name"] for p in players]

    fig.add_trace(go.Scatter3d(
        x=xs, y=ys, z=[z + 1.0 for z in zs],
        mode='markers', name=group_name,
        text=names, hovertemplate='%{text}<extra></extra>',
        marker=dict(size=6, color=body_color, symbol='circle', opacity=0.95)
    ))
    fig.add_trace(go.Scatter3d(
        x=xs, y=ys, z=[z + 2.2 for z in zs],
        mode='markers+text', name=f'{group_name} (頭部)', showlegend=False,
        text=names, textposition='top center',
        textfont=dict(size=10, color='#111111'),
        hovertemplate='%{text}<extra></extra>',
        marker=dict(size=3.8, color='#F1C27D', symbol='circle', opacity=0.98)
    ))


eff_ev, eff_la, eff_sa = apply_batter_controls(
    exit_velo_kmh, launch_angle, spray_angle, batter_side, swing_timing, swing_approach
)
pitch_traj = simulate_pitch(pitch_type, n_steps=14)
traj, landing_pos, flight_dist, final_dist, max_height, hit_result = simulate_baseball(
    eff_ev, eff_la, eff_sa, backspin, sidespin, altitude, temp_c, stadium
)

col1, col2, col3, col4 = st.columns([1.4, 1, 1, 1])
col1.metric("擊球結果", hit_result or "進行中")
col2.metric("實際初速/仰角", f"{eff_ev:.0f} km/h / {eff_la:.0f}°")
col3.metric("落點/過牆距離", f"{flight_dist:.1f} m")
col4.metric("最高高度", f"{max_height:.1f} m")

if st.button("💾 儲存這球數據到比較表"):
    st.session_state.history.append({
        "球場": selected_stadium_name.split(" ")[0],
        "打席": batter_side,
        "時機": swing_timing,
        "策略": swing_approach,
        "結果": hit_result,
        "初速(km/h)": round(eff_ev, 1),
        "仰角(°)": round(eff_la, 1),
        "噴射角(°)": round(eff_sa, 1),
        "飛行距離(m)": round(flight_dist, 1),
        "最高點(m)": round(max_height, 1)
    })

fig = go.Figure()

angles = np.linspace(-45, 45, 50)
wall_x, wall_y, wall_z = [], [], []
for a in angles:
    wd, wh = get_wall_info(a, stadium)
    wall_x.append(wd * np.sin(np.radians(a)))
    wall_y.append(wd * np.cos(np.radians(a)))
    wall_z.append(wh)

wall_x = np.asarray(wall_x, dtype=float)
wall_y = np.asarray(wall_y, dtype=float)
wall_z = np.asarray(wall_z, dtype=float)

# 0. 實心透明地板（地底遮罩）
if show_ground_shield:
    gx = np.linspace(-165, 165, 2)
    gy = np.linspace(-85, 190, 2)
    GX, GY = np.meshgrid(gx, gy)
    GZ = np.full_like(GX, -0.6)
    fig.add_trace(go.Surface(
        x=GX, y=GY, z=GZ,
        colorscale=[[0, '#1B263B'], [1, '#1B263B']],
        showscale=False, name='地底遮罩', hoverinfo='skip', opacity=0.98
    ))

# 1. 外野綠草地
r_grid = np.linspace(0, 1, 15)
a_grid = np.radians(angles)
R, A = np.meshgrid(r_grid, a_grid)
wall_dists = np.array([get_wall_info(a, stadium)[0] for a in angles])[:, None]
X_grass = (R * wall_dists) * np.sin(A)
Y_grass = (R * wall_dists) * np.cos(A)
Z_grass = np.zeros_like(X_grass)

fig.add_trace(go.Surface(
    x=X_grass, y=Y_grass, z=Z_grass,
    colorscale=[[0, '#4C9A2A'], [1, '#68BB59']],
    showscale=False, name='外野草地', hoverinfo='skip', opacity=0.96
))

# 2. 內野紅土區
infield_r = np.linspace(0, 29.0, 8)
R_in, A_in = np.meshgrid(infield_r, a_grid)
X_dirt = R_in * np.sin(A_in)
Y_dirt = R_in * np.cos(A_in)
Z_dirt = np.full_like(X_dirt, 0.05)

fig.add_trace(go.Surface(
    x=X_dirt, y=Y_dirt, z=Z_dirt,
    colorscale=[[0, '#C68B59'], [1, '#D49A6A']],
    showscale=False, name='內野紅土', hoverinfo='skip', opacity=1.0
))

# 3. 實體立體全壘打牆
X_wall = np.vstack([wall_x, wall_x])
Y_wall = np.vstack([wall_y, wall_y])
Z_wall = np.vstack([np.zeros_like(wall_z), wall_z])

fig.add_trace(go.Surface(
    x=X_wall, y=Y_wall, z=Z_wall,
    colorscale=[[0, stadium["wall_color"]], [1, stadium["wall_color"]]],
    showscale=False, name='全壘打圍牆', hoverinfo='skip', opacity=0.95
))

# 4. 外野看台結構
stand_depth = np.linspace(0, 22, 10)
X_of_stands = np.asarray(np.outer(np.sin(a_grid), stand_depth) + wall_x[:, None], dtype=float)
Y_of_stands = np.asarray(np.outer(np.cos(a_grid), stand_depth) + wall_y[:, None], dtype=float)
Z_of_stands = np.asarray(wall_z[:, None] + (stand_depth[None, :] * 0.45), dtype=float)

fig.add_trace(go.Surface(
    x=X_of_stands, y=Y_of_stands, z=Z_of_stands,
    colorscale=[[0, '#495057'], [1, '#6C757D']],
    showscale=False, name='外野看台結構', hoverinfo='skip', opacity=0.92
))

# 5. 內野 U 型看台結構
u_t = np.linspace(-1, 1, 70)
u_x = u_t * (stadium["lf"] * np.sin(np.radians(45)) + 6)
u_y = (np.abs(u_t) ** 1.35) * (stadium["lf"] * np.cos(np.radians(45))) - 18.0

in_depth = np.linspace(0, 24, 10)
nx = np.sign(u_x) * 0.7
nx[np.abs(u_x) < 12] = u_x[np.abs(u_x) < 12] / 18.0
ny = -np.sqrt(np.maximum(0.1, 1.0 - nx**2))

X_in_stands = np.asarray(u_x[:, None] + np.outer(nx, in_depth), dtype=float)
Y_in_stands = np.asarray(u_y[:, None] + np.outer(ny, in_depth), dtype=float)
Z_in_stands = np.broadcast_to(1.2 + (in_depth[None, :] * 0.55), X_in_stands.shape).copy()

fig.add_trace(go.Surface(
    x=X_in_stands, y=Y_in_stands, z=Z_in_stands,
    colorscale=[[0, '#343A40'], [1, '#495057']],
    showscale=False, name='內野看台結構', hoverinfo='skip', opacity=0.92
))

# 6. 看台觀眾
if show_crowd:
    rng = np.random.default_rng(42)
    palette = ["#FF595E", "#FFCA3A", "#8AC926", "#1982C4", "#6A4C93", "#F1FAEE", "#F4A261"]

    of_rows, of_cols = Z_of_stands.shape
    of_n = min(350, of_rows * of_cols)
    of_idx_i = rng.integers(0, of_rows, size=of_n)
    of_idx_j = rng.integers(0, of_cols, size=of_n)
    ox = X_of_stands[of_idx_i, of_idx_j] + rng.normal(0, 0.8, size=of_n)
    oy = Y_of_stands[of_idx_i, of_idx_j] + rng.normal(0, 0.8, size=of_n)
    oz = Z_of_stands[of_idx_i, of_idx_j] + 0.6

    in_rows, in_cols = Z_in_stands.shape
    in_n = min(350, in_rows * in_cols)
    in_idx_i = rng.integers(0, in_rows, size=in_n)
    in_idx_j = rng.integers(0, in_cols, size=in_n)
    ix = X_in_stands[in_idx_i, in_idx_j] + rng.normal(0, 0.8, size=in_n)
    iy = Y_in_stands[in_idx_i, in_idx_j] + rng.normal(0, 0.8, size=in_n)
    iz = Z_in_stands[in_idx_i, in_idx_j] + 0.6

    cx = np.concatenate([ox, ix])
    cy = np.concatenate([oy, iy])
    cz = np.concatenate([oz, iz])
    colors = rng.choice(palette, size=len(cx))

    fig.add_trace(go.Scatter3d(
        x=cx, y=cy, z=cz + 0.5,
        mode='markers', name='觀眾 (身體)', hoverinfo='skip',
        marker=dict(size=3.0, color=colors, opacity=0.88)
    ))
    fig.add_trace(go.Scatter3d(
        x=cx, y=cy, z=cz + 1.35,
        mode='markers', name='觀眾 (頭部)', hoverinfo='skip',
        marker=dict(size=1.8, color='#F1C27D', opacity=0.92)
    ))

# 7. 場上球員
if show_players:
    batter_x = -1.2 if batter_side.startswith("右") else 1.2
    add_player_group(fig, [{"name": f"打擊者 ({batter_side})", "x": batter_x, "y": stance_offset, "z": 0.1}], "#E63946", "打擊者")
    add_player_group(fig, [
        {"name": "投手 (P)", "x": 0.0, "y": 18.44, "z": 0.25},
        {"name": "捕手 (C)", "x": 0.0, "y": -2.2, "z": 0.1},
    ], "#1D3557", "投手/捕手")
    add_player_group(fig, [
        {"name": "一壘手 (1B)", "x": 20.5, "y": 23.0, "z": 0.1},
        {"name": "二壘手 (2B)", "x": 11.5, "y": 36.0, "z": 0.1},
        {"name": "游擊手 (SS)", "x": -11.5, "y": 36.0, "z": 0.1},
        {"name": "三壘手 (3B)", "x": -20.5, "y": 23.0, "z": 0.1},
    ], "#0077B6", "內野手")

    lf_d = stadium["lf"] * 0.78
    cf_d = stadium["cf"] * 0.80
    rf_d = stadium["rf"] * 0.78
    add_player_group(fig, [
        {"name": "左外野手 (LF)", "x": -lf_d * np.sin(np.radians(28)), "y": lf_d * np.cos(np.radians(28)), "z": 0.1},
        {"name": "中外野手 (CF)", "x": 0.0, "y": cf_d, "z": 0.1},
        {"name": "右外野手 (RF)", "x": rf_d * np.sin(np.radians(28)), "y": rf_d * np.cos(np.radians(28)), "z": 0.1},
    ], "#2A9D8F", "外野手")

# 8. 界外邊線與內野跑壘線
fig.add_trace(go.Scatter3d(
    x=[wall_x[0], 0, wall_x[-1]], y=[wall_y[0], 0, wall_y[-1]], z=[0.1, 0.1, 0.1],
    mode='lines', name='界外邊線', line=dict(color='white', width=4)
))

base_dist = 27.43
bx = [0, base_dist*np.sin(np.radians(45)), 0, -base_dist*np.sin(np.radians(45)), 0]
by = [0, base_dist*np.cos(np.radians(45)), base_dist*np.sqrt(2), base_dist*np.cos(np.radians(45)), 0]
fig.add_trace(go.Scatter3d(
    x=bx, y=by, z=[0.15]*5,
    mode='lines+markers', name='壘包與跑壘線',
    line=dict(color='white', width=3),
    marker=dict(size=4, color='white', symbol='square')
))

# 9. 軌跡與落點
fig.add_trace(go.Scatter3d(
    x=pitch_traj[:, 0], y=pitch_traj[:, 1], z=pitch_traj[:, 2],
    mode='lines', name='投球軌跡參考', line=dict(color='#00B4D8', width=3, dash='dot')
))
fig.add_trace(go.Scatter3d(
    x=traj[:, 0], y=traj[:, 1], z=traj[:, 2],
    mode='lines', name='擊球軌跡參考', line=dict(color='#FF2A2A', width=5)
))
fig.add_trace(go.Scatter3d(
    x=[landing_pos[0]], y=[landing_pos[1]], z=[landing_pos[2] + 0.3],
    mode='markers', name='落點 / 過牆點',
    marker=dict(size=8, color='#FFD166', symbol='diamond', line=dict(color='black', width=1))
))

init_bat_x, init_bat_y, init_bat_z = get_bat_segment(0.0, batter_side, stance_offset)
bat_trace_idx = len(fig.data)
fig.add_trace(go.Scatter3d(
    x=init_bat_x, y=init_bat_y, z=init_bat_z,
    mode='lines', name='球棒', line=dict(color='#D4A373', width=9)
))
ball_trace_idx = len(fig.data)
fig.add_trace(go.Scatter3d(
    x=[pitch_traj[0, 0]], y=[pitch_traj[0, 1]], z=[pitch_traj[0, 2]],
    mode='markers', name='棒球',
    marker=dict(size=7, color='white', line=dict(color='#E63946', width=2))
))
trail_trace_idx = len(fig.data)
fig.add_trace(go.Scatter3d(
    x=[pitch_traj[0, 0]], y=[pitch_traj[0, 1]], z=[pitch_traj[0, 2]],
    mode='lines', name='動態尾跡', line=dict(color='#FFD166', width=6)
))

if enable_animation:
    hit_sample_idx = np.linspace(0, len(traj) - 1, 24, dtype=int)
    hit_pts = traj[hit_sample_idx]
    frames = []

    for i in range(len(pitch_traj)):
        swing_p = max(0.0, (i - len(pitch_traj) * 0.65) / (len(pitch_traj) * 0.35))
        bx_s, by_s, bz_s = get_bat_segment(min(0.55, swing_p * 0.55), batter_side, stance_offset)
        frames.append(go.Frame(
            name=f"p_{i}",
            data=[
                go.Scatter3d(x=bx_s, y=by_s, z=bz_s),
                go.Scatter3d(x=[pitch_traj[i, 0]], y=[pitch_traj[i, 1]], z=[pitch_traj[i, 2]]),
                go.Scatter3d(x=pitch_traj[:i + 1, 0], y=pitch_traj[:i + 1, 1], z=pitch_traj[:i + 1, 2],
                             line=dict(color='#00B4D8', width=6)),
            ],
            traces=[bat_trace_idx, ball_trace_idx, trail_trace_idx]
        ))

    for i in range(len(hit_pts)):
        swing_p = min(1.0, 0.55 + (i / 5.0) * 0.45)
        bx_s, by_s, bz_s = get_bat_segment(swing_p, batter_side, stance_offset)
        frames.append(go.Frame(
            name=f"h_{i}",
            data=[
                go.Scatter3d(x=bx_s, y=by_s, z=bz_s),
                go.Scatter3d(x=[hit_pts[i, 0]], y=[hit_pts[i, 1]], z=[hit_pts[i, 2]]),
                go.Scatter3d(x=hit_pts[:i + 1, 0], y=hit_pts[:i + 1, 1], z=hit_pts[:i + 1, 2],
                             line=dict(color='#FF2A2A', width=6)),
            ],
            traces=[bat_trace_idx, ball_trace_idx, trail_trace_idx]
        ))

    fig.frames = frames
    updatemenus = [dict(
        type="buttons",
        showactive=False,
        x=0.02, y=0.04,
        buttons=[
            dict(
                label="▶ 播放",
                method="animate",
                args=[None, {"frame": {"duration": 65, "redraw": True}, "fromcurrent": True, "transition": {"duration": 0}}]
            ),
            dict(
                label="⏸ 暫停",
                method="animate",
                args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}}]
            ),
        ]
    )]
else:
    updatemenus = []

ex, ey, ez = preset["eye"]
cx, cy, cz = preset["center"]
camera_dict = dict(
    eye=dict(x=ex / cam_zoom, y=ey / cam_zoom, z=max(0.05, ez) / cam_zoom),
    center=dict(x=cx, y=cy, z=cz),
    up=dict(x=0.0, y=0.0, z=1.0),
)

fig.update_layout(
    showlegend=show_legend,
    legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0),
    scene=dict(
        xaxis=dict(title='左右 (m)', range=[-145, 145], backgroundcolor="#D8F3DC", gridcolor="white"),
        yaxis=dict(title='距離 (m)', range=[-65, 170], backgroundcolor="#D8F3DC", gridcolor="white"),
        zaxis=dict(title='高度 (m)', range=[-6, 58], backgroundcolor="#EDF6F9", gridcolor="white"),
        aspectmode='manual',
        aspectratio=dict(x=1.35, y=1.25, z=0.45),
        camera=camera_dict,
        dragmode='orbit',
    ),
    updatemenus=updatemenus,
    margin=dict(l=0, r=0, b=0, t=20),
    height=540,
)

chart_key = (
    f"stadium_3d_{camera_mode}_{rk}_{selected_stadium_name}_{cam_zoom:.2f}_"
    f"{batter_side}_{stance_offset:.1f}_{swing_timing}_{swing_approach}"
)
st.plotly_chart(fig, use_container_width=True, key=chart_key, config={"scrollZoom": True, "displaylogo": False})

if st.session_state.history:
    st.subheader("📊 擊球測試紀錄表")
    df = pd.DataFrame(st.session_state.history)
    st.dataframe(df, use_container_width=True)
    c1, c2 = st.columns([1, 5])
    with c1:
        st.download_button(
            "📥 下載 CSV",
            df.to_csv(index=False).encode("utf-8-sig"),
            "stadium_crowd_records.csv",
            "text/csv"
        )
    with c2:
        if st.button("🗑️ 清空紀錄"):
            st.session_state.history = []
            st.rerun()
