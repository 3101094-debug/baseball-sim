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

st.title("⚾ 棒球擊球 3D 物理模擬器")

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
        "eye": (-0.015, -0.05, 0.055),
        "center": (0.0, 0.35, 0.03),
    },
    "捕手後方視角": {
        "eye": (0.0, -0.14, 0.065),
        "center": (0.0, 0.38, 0.03),
    },
    "全景轉播視角": {
        "eye": (0.0, -1.35, 0.68),
        "center": (0.0, 0.25, 0.02),
    },
    "高空俯瞰視角": {
        "eye": (0.0, -0.18, 2.05),
        "center": (0.0, 0.22, 0.0),
    },
}

if "history" not in st.session_state:
    st.session_state.history = []
if "game_records" not in st.session_state:
    st.session_state.game_records = []
if "cam_reset_nonce" not in st.session_state:
    st.session_state.cam_reset_nonce = 0
if "last_pitch" not in st.session_state:
    st.session_state.last_pitch = None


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


def _box_mesh(cx, cy, cz, sx, sy, sz):
    """建立軸對齊長方體的 Mesh3d 頂點與三角形索引（用於軀幹、帽簷、手套）"""
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    vx = np.array([
        cx - hx, cx + hx, cx + hx, cx - hx,
        cx - hx, cx + hx, cx + hx, cx - hx,
    ], dtype=float)
    vy = np.array([
        cy - hy, cy - hy, cy + hy, cy + hy,
        cy - hy, cy - hy, cy + hy, cy + hy,
    ], dtype=float)
    vz = np.array([
        cz - hz, cz - hz, cz - hz, cz - hz,
        cz + hz, cz + hz, cz + hz, cz + hz,
    ], dtype=float)
    i = [0, 0, 4, 4, 0, 1, 2, 3, 0, 4, 1, 5]
    j = [1, 2, 5, 6, 4, 5, 6, 7, 3, 7, 2, 6]
    k = [2, 3, 6, 7, 5, 1, 7, 4, 7, 3, 6, 2]
    return vx, vy, vz, i, j, k


def add_detailed_players(
    fig, players, jersey_color, cap_color, group_name,
    facing_y=1.0, glove_color="#78350F", show_labels=True
):
    """立體分段人形：雙腿＋球襪、球衣軀幹（Mesh3d）、手臂與手套、頭部、球帽與帽簷"""
    none_x, none_y, none_z = [], [], []
    leg_x, leg_y, leg_z = [], [], []
    arm_x, arm_y, arm_z = [], [], []
    glove_x, glove_y, glove_z = [], [], []
    torso_vx, torso_vy, torso_vz, torso_i, torso_j, torso_k = [], [], [], [], [], []
    brim_vx, brim_vy, brim_vz, brim_i, brim_j, brim_k = [], [], [], [], [], []
    v_offset = 0
    b_offset = 0

    head_x, head_y, head_z = [], [], []
    cap_x, cap_y, cap_z = [], [], []
    label_x, label_y, label_z, label_txt = [], [], [], []

    dir_sign = 1.0 if facing_y >= 0 else -1.0

    for p in players:
        x, y, z = float(p["x"]), float(p["y"]), float(p["z"])
        name = p["name"]

        # 左/右腿（髖到踝）
        for side in (-0.22, 0.22):
            leg_x.extend([x + side, x + side, None])
            leg_y.extend([y, y + 0.08 * dir_sign, None])
            leg_z.extend([z + 0.92, z + 0.05, None])

        # 軀幹（立體方塊，比例更接近球衣）
        bx, by, bz, bi, bj, bk = _box_mesh(x, y, z + 1.25, 0.72, 0.40, 0.74)
        torso_vx.extend(bx); torso_vy.extend(by); torso_vz.extend(bz)
        torso_i.extend([v + v_offset for v in bi])
        torso_j.extend([v + v_offset for v in bj])
        torso_k.extend([v + v_offset for v in bk])
        v_offset += 8

        # 雙臂（投球/守備微張）
        arm_x.extend([x - 0.36, x - 0.62, x - 0.52, None])
        arm_y.extend([y + 0.05 * dir_sign, y + 0.32 * dir_sign, y + 0.48 * dir_sign, None])
        arm_z.extend([z + 1.54, z + 1.22, z + 1.18, None])

        arm_x.extend([x + 0.36, x + 0.58, x + 0.45, None])
        arm_y.extend([y + 0.05 * dir_sign, y + 0.22 * dir_sign, y + 0.30 * dir_sign, None])
        arm_z.extend([z + 1.54, z + 1.28, z + 1.20, None])

        # 守備手套（投手/野手）
        if group_name != "打擊者":
            glove_x.append(x - 0.52)
            glove_y.append(y + 0.48 * dir_sign)
            glove_z.append(z + 1.18)

        # 頭部
        head_x.append(x)
        head_y.append(y)
        head_z.append(z + 1.86)

        # 球帽穹頂 + 帽簷（前伸）
        cap_x.append(x)
        cap_y.append(y)
        cap_z.append(z + 2.04)

        brim_y_center = y + 0.28 * dir_sign
        rx, ry, rz, ri, rj, rk = _box_mesh(x, brim_y_center, z + 1.98, 0.44, 0.30, 0.07)
        brim_vx.extend(rx); brim_vy.extend(ry); brim_vz.extend(rz)
        brim_i.extend([v + b_offset for v in ri])
        brim_j.extend([v + b_offset for v in rj])
        brim_k.extend([v + b_offset for v in rk])
        b_offset += 8

        if show_labels:
            label_x.append(x)
            label_y.append(y)
            label_z.append(z + 2.38)
            label_txt.append(name)

    if leg_x:
        fig.add_trace(go.Scatter3d(
            x=leg_x, y=leg_y, z=leg_z,
            mode='lines', name=f'{group_name} (腿)', showlegend=False, hoverinfo='skip',
            line=dict(color='#1E293B', width=7)
        ))
    if arm_x:
        fig.add_trace(go.Scatter3d(
            x=arm_x, y=arm_y, z=arm_z,
            mode='lines', name=f'{group_name} (臂)', showlegend=False, hoverinfo='skip',
            line=dict(color=jersey_color, width=5)
        ))
    if torso_vx:
        fig.add_trace(go.Mesh3d(
            x=torso_vx, y=torso_vy, z=torso_vz,
            i=torso_i, j=torso_j, k=torso_k,
            color=jersey_color, opacity=0.98,
            name=group_name, hoverinfo='skip', showlegend=False,
            flatshading=True
        ))
    if brim_vx:
        fig.add_trace(go.Mesh3d(
            x=brim_vx, y=brim_vy, z=brim_vz,
            i=brim_i, j=brim_j, k=brim_k,
            color=cap_color, opacity=1.0,
            name=f'{group_name} (帽簷)', hoverinfo='skip', showlegend=False,
            flatshading=True
        ))
    if glove_x:
        fig.add_trace(go.Scatter3d(
            x=glove_x, y=glove_y, z=glove_z,
            mode='markers', name=f'{group_name} (手套)', showlegend=False, hoverinfo='skip',
            marker=dict(size=5.5, color=glove_color, symbol='diamond', opacity=0.98)
        ))
    if head_x:
        fig.add_trace(go.Scatter3d(
            x=head_x, y=head_y, z=head_z,
            mode='markers', name=group_name,
            text=[p["name"] for p in players], hovertemplate='%{text}<extra></extra>',
            marker=dict(size=7.0, color='#F1C27D', opacity=0.99)
        ))
    if cap_x:
        fig.add_trace(go.Scatter3d(
            x=cap_x, y=cap_y, z=cap_z,
            mode='markers', name=f'{group_name} (帽)', showlegend=False, hoverinfo='skip',
            marker=dict(size=7.4, color=cap_color, opacity=1.0)
        ))
    if show_labels and label_txt:
        fig.add_trace(go.Scatter3d(
            x=label_x, y=label_y, z=label_z,
            mode='text', name=f'{group_name} (名)', showlegend=False, hoverinfo='skip',
            text=label_txt, textfont=dict(size=10, color='#0F172A')
        ))


def build_stadium_fig(
    stadium, camera_mode, cam_zoom, rk,
    show_players, show_crowd, show_ground_shield, show_legend,
    pitch_traj, traj, landing_pos,
    enable_animation=True, is_right_batter=True, batter_y=0.0, chart_prefix="sim",
    show_player_labels=True
):
    def bat_line(swing_progress):
        pivot_x = -1.05 if is_right_batter else 1.05
        ang = (
            np.radians(-115.0 + 180.0 * swing_progress)
            if is_right_batter
            else np.radians(-65.0 - 180.0 * swing_progress)
        )
        bat_len = 1.65
        tip_x = pivot_x + bat_len * np.cos(ang)
        tip_y = batter_y + bat_len * np.sin(ang)
        tip_z = 1.05 + 0.18 - 0.25 * np.sin(swing_progress * np.pi)
        return [pivot_x, tip_x], [batter_y, tip_y], [1.05, tip_z]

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

    if show_ground_shield:
        gx = np.linspace(-165, 165, 2)
        gy = np.linspace(-85, 190, 2)
        GX, GY = np.meshgrid(gx, gy)
        GZ = np.full_like(GX, -0.6)
        fig.add_trace(go.Surface(
            x=GX, y=GY, z=GZ,
            colorscale=[[0, '#0F172A'], [1, '#0F172A']],
            showscale=False, name='地底遮罩', hoverinfo='skip', opacity=0.99
        ))

    r_grid = np.linspace(0, 1, 15)
    a_grid = np.radians(angles)
    R, A = np.meshgrid(r_grid, a_grid)
    wall_dists = np.array([get_wall_info(a, stadium)[0] for a in angles])[:, None]
    fig.add_trace(go.Surface(
        x=(R * wall_dists) * np.sin(A),
        y=(R * wall_dists) * np.cos(A),
        z=np.zeros_like(R),
        colorscale=[[0, '#4C9A2A'], [1, '#68BB59']],
        showscale=False, name='外野草地', hoverinfo='skip', opacity=0.97
    ))

    infield_r = np.linspace(0, 29.0, 8)
    R_in, A_in = np.meshgrid(infield_r, a_grid)
    fig.add_trace(go.Surface(
        x=R_in * np.sin(A_in), y=R_in * np.cos(A_in), z=np.full_like(R_in, 0.05),
        colorscale=[[0, '#C68B59'], [1, '#D49A6A']],
        showscale=False, name='內野紅土', hoverinfo='skip', opacity=1.0
    ))

    fig.add_trace(go.Surface(
        x=np.vstack([wall_x, wall_x]), y=np.vstack([wall_y, wall_y]),
        z=np.vstack([np.zeros_like(wall_z), wall_z]),
        colorscale=[[0, stadium["wall_color"]], [1, stadium["wall_color"]]],
        showscale=False, name='全壘打圍牆', hoverinfo='skip', opacity=0.96
    ))

    stand_depth = np.linspace(0, 22, 10)
    X_of = np.asarray(np.outer(np.sin(a_grid), stand_depth) + wall_x[:, None], dtype=float)
    Y_of = np.asarray(np.outer(np.cos(a_grid), stand_depth) + wall_y[:, None], dtype=float)
    Z_of = np.asarray(wall_z[:, None] + (stand_depth[None, :] * 0.45), dtype=float)
    fig.add_trace(go.Surface(
        x=X_of, y=Y_of, z=Z_of,
        colorscale=[[0, '#475569'], [1, '#64748B']],
        showscale=False, name='外野看台', hoverinfo='skip', opacity=0.92
    ))

    u_t = np.linspace(-1, 1, 70)
    u_x = u_t * (stadium["lf"] * np.sin(np.radians(45)) + 6)
    u_y = (np.abs(u_t) ** 1.35) * (stadium["lf"] * np.cos(np.radians(45))) - 18.0
    in_depth = np.linspace(0, 24, 10)
    nx = np.sign(u_x) * 0.7
    nx[np.abs(u_x) < 12] = u_x[np.abs(u_x) < 12] / 18.0
    ny = -np.sqrt(np.maximum(0.1, 1.0 - nx**2))
    X_in = np.asarray(u_x[:, None] + np.outer(nx, in_depth), dtype=float)
    Y_in = np.asarray(u_y[:, None] + np.outer(ny, in_depth), dtype=float)
    Z_in = np.broadcast_to(1.2 + (in_depth[None, :] * 0.55), X_in.shape).copy()
    fig.add_trace(go.Surface(
        x=X_in, y=Y_in, z=Z_in,
        colorscale=[[0, '#334155'], [1, '#475569']],
        showscale=False, name='內野看台', hoverinfo='skip', opacity=0.92
    ))

    if show_crowd:
        rng = np.random.default_rng(42)
        palette = ["#FF595E", "#FFCA3A", "#8AC926", "#1982C4", "#6A4C93", "#F1FAEE", "#F4A261"]
        of_idx_i = rng.integers(0, Z_of.shape[0], size=320)
        of_idx_j = rng.integers(0, Z_of.shape[1], size=320)
        in_idx_i = rng.integers(0, Z_in.shape[0], size=320)
        in_idx_j = rng.integers(0, Z_in.shape[1], size=320)
        cx = np.concatenate([X_of[of_idx_i, of_idx_j], X_in[in_idx_i, in_idx_j]])
        cy = np.concatenate([Y_of[of_idx_i, of_idx_j], Y_in[in_idx_i, in_idx_j]])
        cz = np.concatenate([Z_of[of_idx_i, of_idx_j], Z_in[in_idx_i, in_idx_j]]) + 0.6
        colors = rng.choice(palette, size=len(cx))
        fig.add_trace(go.Scatter3d(
            x=cx, y=cy, z=cz + 0.5, mode='markers', name='觀眾', hoverinfo='skip',
            marker=dict(size=3.0, color=colors, opacity=0.88)
        ))

    if show_players:
        bx_pos = -1.2 if is_right_batter else 1.2
        add_detailed_players(
            fig, [{"name": "打擊者", "x": bx_pos, "y": batter_y, "z": 0.1}],
            "#DC2626", "#991B1B", "打擊者", facing_y=1.0, show_labels=show_player_labels
        )
        add_detailed_players(
            fig, [{"name": "投手 (P)", "x": 0.0, "y": 18.44, "z": 0.25}],
            "#1E3A8A", "#0F172A", "投手", facing_y=-1.0, show_labels=show_player_labels
        )
        add_detailed_players(
            fig, [{"name": "捕手 (C)", "x": 0.0, "y": -2.2, "z": 0.1}],
            "#1D4ED8", "#0F172A", "捕手", facing_y=1.0, show_labels=show_player_labels
        )
        add_detailed_players(
            fig, [
                {"name": "一壘手 (1B)", "x": 20.5, "y": 23.0, "z": 0.1},
                {"name": "二壘手 (2B)", "x": 11.5, "y": 36.0, "z": 0.1},
                {"name": "游擊手 (SS)", "x": -11.5, "y": 36.0, "z": 0.1},
                {"name": "三壘手 (3B)", "x": -20.5, "y": 23.0, "z": 0.1},
            ],
            "#0284C7", "#0C4A6E", "內野手", facing_y=-1.0, show_labels=show_player_labels
        )
        lf_d, cf_d, rf_d = stadium["lf"] * 0.78, stadium["cf"] * 0.80, stadium["rf"] * 0.78
        add_detailed_players(
            fig, [
                {"name": "左外野手 (LF)", "x": -lf_d * np.sin(np.radians(28)), "y": lf_d * np.cos(np.radians(28)), "z": 0.1},
                {"name": "中外野手 (CF)", "x": 0.0, "y": cf_d, "z": 0.1},
                {"name": "右外野手 (RF)", "x": rf_d * np.sin(np.radians(28)), "y": rf_d * np.cos(np.radians(28)), "z": 0.1},
            ],
            "#0D9488", "#134E4A", "外野手", facing_y=-1.0, show_labels=show_player_labels
        )

    fig.add_trace(go.Scatter3d(
        x=[wall_x[0], 0, wall_x[-1]], y=[wall_y[0], 0, wall_y[-1]], z=[0.1, 0.1, 0.1],
        mode='lines', name='界外邊線', line=dict(color='white', width=4)
    ))
    base_dist = 27.43
    bx = [0, base_dist*np.sin(np.radians(45)), 0, -base_dist*np.sin(np.radians(45)), 0]
    by = [0, base_dist*np.cos(np.radians(45)), base_dist*np.sqrt(2), base_dist*np.cos(np.radians(45)), 0]
    fig.add_trace(go.Scatter3d(
        x=bx, y=by, z=[0.15]*5, mode='lines+markers', name='壘包',
        line=dict(color='white', width=3), marker=dict(size=4, color='white', symbol='square')
    ))

    if traj is not None and len(traj) > 1:
        fig.add_trace(go.Scatter3d(
            x=pitch_traj[:, 0], y=pitch_traj[:, 1], z=pitch_traj[:, 2],
            mode='lines', name='投球軌跡', line=dict(color='#00B4D8', width=3, dash='dot')
        ))
        fig.add_trace(go.Scatter3d(
            x=traj[:, 0], y=traj[:, 1], z=traj[:, 2],
            mode='lines', name='擊球軌跡', line=dict(color='#FF2A2A', width=5)
        ))
        fig.add_trace(go.Scatter3d(
            x=[landing_pos[0]], y=[landing_pos[1]], z=[landing_pos[2] + 0.3],
            mode='markers', name='落點',
            marker=dict(size=8, color='#FFD166', symbol='diamond', line=dict(color='black', width=1))
        ))

    init_bx, init_by, init_bz = bat_line(0.0)
    bat_idx = len(fig.data)
    fig.add_trace(go.Scatter3d(x=init_bx, y=init_by, z=init_bz, mode='lines', name='球棒', line=dict(color='#D4A373', width=9)))
    ball_idx = len(fig.data)
    fig.add_trace(go.Scatter3d(x=[pitch_traj[0, 0]], y=[pitch_traj[0, 1]], z=[pitch_traj[0, 2]], mode='markers', name='棒球', marker=dict(size=7, color='white', line=dict(color='#E63946', width=2))))
    trail_idx = len(fig.data)
    fig.add_trace(go.Scatter3d(x=[pitch_traj[0, 0]], y=[pitch_traj[0, 1]], z=[pitch_traj[0, 2]], mode='lines', name='尾跡', line=dict(color='#FFD166', width=6)))

    updatemenus = []
    if enable_animation and traj is not None and len(traj) > 1:
        hit_pts = traj[np.linspace(0, len(traj) - 1, 24, dtype=int)]
        frames = []
        for i in range(len(pitch_traj)):
            swing_p = max(0.0, (i - len(pitch_traj) * 0.65) / (len(pitch_traj) * 0.35))
            bx_s, by_s, bz_s = bat_line(min(0.55, swing_p * 0.55))
            frames.append(go.Frame(
                name=f"p_{i}",
                data=[
                    go.Scatter3d(x=bx_s, y=by_s, z=bz_s),
                    go.Scatter3d(x=[pitch_traj[i, 0]], y=[pitch_traj[i, 1]], z=[pitch_traj[i, 2]]),
                    go.Scatter3d(x=pitch_traj[:i + 1, 0], y=pitch_traj[:i + 1, 1], z=pitch_traj[:i + 1, 2], line=dict(color='#00B4D8', width=6)),
                ],
                traces=[bat_idx, ball_idx, trail_idx]
            ))
        for i in range(len(hit_pts)):
            swing_p = min(1.0, 0.55 + (i / 5.0) * 0.45)
            bx_s, by_s, bz_s = bat_line(swing_p)
            frames.append(go.Frame(
                name=f"h_{i}",
                data=[
                    go.Scatter3d(x=bx_s, y=by_s, z=bz_s),
                    go.Scatter3d(x=[hit_pts[i, 0]], y=[hit_pts[i, 1]], z=[hit_pts[i, 2]]),
                    go.Scatter3d(x=hit_pts[:i + 1, 0], y=hit_pts[:i + 1, 1], z=hit_pts[:i + 1, 2], line=dict(color='#FF2A2A', width=6)),
                ],
                traces=[bat_idx, ball_idx, trail_idx]
            ))
        fig.frames = frames
        updatemenus = [dict(
            type="buttons", showactive=False, x=0.02, y=0.04,
            buttons=[
                dict(label="▶ 播放", method="animate", args=[None, {"frame": {"duration": 65, "redraw": True}, "fromcurrent": True, "transition": {"duration": 0}}]),
                dict(label="⏸ 暫停", method="animate", args=[[None], {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}}]),
            ]
        )]

    preset = CAMERA_PRESETS.get(camera_mode, CAMERA_PRESETS["全景轉播視角"])
    ex, ey, ez = preset["eye"]
    cx, cy, cz = preset["center"]
    camera_dict = dict(
        eye=dict(x=ex / cam_zoom, y=ey / cam_zoom, z=max(0.03, ez) / cam_zoom),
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

    chart_key = f"{chart_prefix}_{camera_mode}_{rk}_{stadium['lf']}_{cam_zoom:.2f}_{is_right_batter}_{batter_y:.1f}_{show_player_labels}"
    st.plotly_chart(fig, use_container_width=True, key=chart_key, config={"scrollZoom": True, "displaylogo": False})


tab_sim, tab_game = st.tabs(["📐 3D 物理模擬器（純物理）", "🎮 打擊小遊戲（揮棒＋數值結算）"])

with tab_sim:
    with st.sidebar:
        st.header("🏟️ 球場與視角")
        selected_stadium_name = st.selectbox("選擇球場", list(STADIUMS.keys()), key="sim_std")
        stadium = STADIUMS[selected_stadium_name]
        st.info(stadium["desc"])

        camera_mode = st.selectbox("視角", list(CAMERA_PRESETS.keys()), index=0, key="sim_cam")
        rk = st.session_state.cam_reset_nonce
        cam_zoom = st.slider("縮放倍率（越大越近）", 0.4, 2.5, 1.0, 0.05, key=f"sim_zoom_{rk}")
        if st.button("🔄 重設鏡頭", key="sim_reset"):
            st.session_state.cam_reset_nonce += 1
            st.rerun()

        st.header("🏏 擊球物理參數")
        exit_velo_kmh = st.slider("擊球初速 (km/h)", 80, 195, 168, 1, key="sim_ev")
        launch_angle = st.slider("仰角 Launch Angle (°)", -15, 65, 29, 1, key="sim_la")
        spray_angle = st.slider("噴射角 Spray Angle (°)", -55, 55, -18, 1, key="sim_sa")
        backspin = st.slider("下旋/上旋 RPM", -2500, 4000, 2200, 100, key="sim_bs")
        sidespin = st.slider("側旋 RPM", -2500, 2500, 0, 100, key="sim_ss")
        altitude = st.slider("海拔 (m)", 0, 1650, stadium["alt"], 10, key="sim_alt")
        temp_c = st.slider("氣溫 (°C)", 5, 40, 25, 1, key="sim_temp")

        st.header("👁️ 顯示設定")
        show_players = st.checkbox("顯示精緻球員", value=True, key="sim_players")
        show_player_labels = st.checkbox("顯示球員名稱標籤", value=True, key="sim_labels")
        show_crowd = st.checkbox("顯示看台觀眾", value=True, key="sim_crowd")
        show_ground_shield = st.checkbox("實心防地底遮罩", value=True, key="sim_shield")
        show_legend = st.checkbox("顯示圖例", value=False, key="sim_legend")
        enable_animation = st.checkbox("啟用軌跡動畫", value=True, key="sim_anim")

    pitch_traj = simulate_pitch("四縫線直球", n_steps=14)
    traj, landing_pos, flight_dist, final_dist, max_height, hit_result = simulate_baseball(
        exit_velo_kmh, launch_angle, spray_angle, backspin, sidespin, altitude, temp_c, stadium
    )

    c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1])
    c1.metric("擊球結果", hit_result or "進行中")
    c2.metric("落點/過牆距離", f"{flight_dist:.1f} m")
    c3.metric("最終停留距離", f"{final_dist:.1f} m")
    c4.metric("最高高度", f"{max_height:.1f} m")

    if st.button("💾 儲存這球數據到比較表", key="sim_save"):
        st.session_state.history.append({
            "球場": selected_stadium_name.split(" ")[0],
            "結果": hit_result,
            "初速(km/h)": exit_velo_kmh,
            "仰角(°)": launch_angle,
            "噴射角(°)": spray_angle,
            "飛行距離(m)": round(flight_dist, 1),
            "最高點(m)": round(max_height, 1)
        })

    build_stadium_fig(
        stadium, camera_mode, cam_zoom, st.session_state.cam_reset_nonce,
        show_players, show_crowd, show_ground_shield, show_legend,
        pitch_traj, traj, landing_pos, enable_animation=enable_animation,
        is_right_batter=True, batter_y=0.0, chart_prefix="sim",
        show_player_labels=show_player_labels
    )

    if st.session_state.history:
        st.subheader("📊 物理模擬紀錄表")
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)

with tab_game:
    g_col1, g_col2, g_col3, g_col4 = st.columns(4)
    game_std_name = g_col1.selectbox("比賽球場", list(STADIUMS.keys()), key="game_std")
    game_side = g_col2.radio("打擊慣用", ["右打", "左打"], horizontal=True, key="game_side")
    game_pitch_type = g_col3.selectbox("投手球種", ["四縫線直球", "曲球 (下墜)", "滑球 (外角橫移)"], key="game_ptype")
    game_timing = g_col4.select_slider("揮棒時機", options=["太早", "偏早", "準時", "偏慢", "太慢"], value="準時", key="game_timing")

    game_cam = st.selectbox("遊戲視角", ["打擊者第一人稱視角", "捕手後方視角", "全景轉播視角"], index=0, key="game_cam")
    game_zoom = st.slider("縮放倍率", 0.5, 2.2, 1.0, 0.05, key="game_zoom")

    if st.button("⚡ 投出並揮棒！", type="primary", use_container_width=True):
        std = STADIUMS[game_std_name]
        is_right = (game_side == "右打")
        rng = np.random.default_rng()
        pitch_speed = float(rng.integers(132, 160))

        timing_quality = {"太早": 0.35, "偏早": 0.72, "準時": 1.0, "偏慢": 0.74, "太慢": 0.32}[game_timing]
        timing_spray = {"太早": -26.0, "偏早": -11.0, "準時": 0.0, "偏慢": 12.0, "太慢": 25.0}[game_timing]
        directed_spray = timing_spray if is_right else -timing_spray

        base_ev = float(rng.normal(158, 8)) * (0.78 + 0.25 * timing_quality)
        base_la = float(np.clip(rng.normal(24, 9) + (6 if game_timing == "太早" else -6 if game_timing == "太慢" else 0), -10, 52))
        pitch_traj = simulate_pitch(game_pitch_type, n_steps=14)
        traj, landing_pos, flight_dist, final_dist, max_height, hit_result = simulate_baseball(
            base_ev, base_la, directed_spray, 2100, 0, std["alt"], 25, std
        )

        record = {
            "球場": game_std_name.split(" ")[0],
            "打席": game_side,
            "球種": game_pitch_type,
            "球速(km/h)": round(pitch_speed, 1),
            "時機": game_timing,
            "擊球初速(km/h)": round(base_ev, 1),
            "仰角(°)": round(base_la, 1),
            "噴射角(°)": round(directed_spray, 1),
            "飛行距離(m)": round(flight_dist, 1),
            "最高點(m)": round(max_height, 1),
            "結果": hit_result,
        }
        st.session_state.game_records.append(record)
        st.session_state.last_pitch = (record, pitch_traj, traj, landing_pos)

    if st.session_state.last_pitch is not None:
        rec, p_traj, h_traj, l_pos = st.session_state.last_pitch
        st.success(f"🎯 結算：{rec['結果']}｜初速 {rec['擊球初速(km/h)']} km/h｜仰角 {rec['仰角(°)']}°｜飛行 {rec['飛行距離(m)']} m｜最高 {rec['最高點(m)']} m")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("擊球初速", f"{rec['擊球初速(km/h)']} km/h")
        m2.metric("仰角 / 噴射角", f"{rec['仰角(°)']}° / {rec['噴射角(°)']}°")
        m3.metric("飛行距離", f"{rec['飛行距離(m)']} m")
        m4.metric("最高高度", f"{rec['最高點(m)']} m")

        build_stadium_fig(
            STADIUMS[game_std_name], game_cam, game_zoom, st.session_state.cam_reset_nonce,
            True, True, True, False,
            p_traj, h_traj, l_pos, enable_animation=True,
            is_right_batter=(game_side == "右打"), batter_y=0.0, chart_prefix="game",
            show_player_labels=True
        )
    else:
        st.info("按上方「⚡ 投出並揮棒！」開始打擊，擊球後會顯示完整數值與 3D 軌跡。")

    if st.session_state.game_records:
        st.subheader("🏆 打擊小遊戲紀錄")
        st.dataframe(pd.DataFrame(st.session_state.game_records), use_container_width=True)
        if st.button("🗑️ 清空小遊戲紀錄", key="clear_game"):
            st.session_state.game_records = []
            st.session_state.last_pitch = None
            st.rerun()
