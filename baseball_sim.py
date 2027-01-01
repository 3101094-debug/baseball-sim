import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="棒球擊球 3D 物理模擬器", page_icon="⚾", layout="wide")
st.title("⚾ 棒球擊球 3D 物理模擬器 (真實球場版)")

STADIUMS = {
    "標準通用球場 (100m / 122m / 100m)": {
        "lf": 100.0, "cf": 122.0, "rf": 100.0,
        "lf_h": 3.0, "cf_h": 3.0, "rf_h": 3.0, "alt": 0,
        "desc": "標準國際賽規格，左右對稱，全壘打牆高 3.0 公尺。"
    },
    "🇹🇼 台北大巨蛋 Taipei Dome": {
        "lf": 102.0, "cf": 122.0, "rf": 102.0,
        "lf_h": 3.5, "cf_h": 3.5, "rf_h": 3.5, "alt": 10,
        "desc": "台灣首座室內巨蛋，全壘打牆高 3.5 公尺，無風雨干擾。"
    },
    "🇹🇼 台中洲際棒球場": {
        "lf": 99.0, "cf": 122.0, "rf": 99.0,
        "lf_h": 3.6, "cf_h": 3.6, "rf_h": 3.6, "alt": 60,
        "desc": "台灣職棒與國際賽重要場地，全壘打牆高 3.6 公尺。"
    },
    "🇹🇼 高雄澄清湖棒球場": {
        "lf": 100.0, "cf": 122.0, "rf": 100.0,
        "lf_h": 3.5, "cf_h": 3.5, "rf_h": 3.5, "alt": 20,
        "desc": "南台灣指標性球場，左右外野 100 公尺，牆高 3.5 公尺。"
    },
    "🇺🇸 波士頓芬威球場 (綠色怪物)": {
        "lf": 94.5, "cf": 118.9, "rf": 92.0,
        "lf_h": 11.3, "cf_h": 5.2, "rf_h": 1.5, "alt": 6,
        "desc": "左外野僅 94.5m 但有高達 11.3m 的「綠色怪物」高牆；右外野標竿僅 92m 牆高 1.5m！"
    },
    "🇺🇸 紐約洋基球場 (左打者天堂)": {
        "lf": 97.0, "cf": 124.4, "rf": 95.7,
        "lf_h": 2.4, "cf_h": 2.4, "rf_h": 2.4, "alt": 15,
        "desc": "右外野僅 95.7 公尺且圍牆低矮 (2.4m)，非常容易出現拉打全壘打。"
    }
}

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("🏟️ 0. 選擇比賽球場")
    selected_stadium_name = st.selectbox("選擇球場", list(STADIUMS.keys()))
    stadium = STADIUMS[selected_stadium_name]
    st.info(stadium["desc"])

    st.header("🏏 1. 擊球初始條件")
    exit_velo_kmh = st.slider("擊球初速 (km/h)", 80, 195, 165, 1)
    launch_angle = st.slider("仰角 Launch Angle (°)", -15, 65, 28, 1)
    spray_angle = st.slider("噴射角 Spray Angle (°) [負左/正右]", -55, 55, -15, 1)

    st.header("🌀 2. 球體自轉 (Spin)")
    backspin = st.slider("下旋/上旋 RPM [正下旋/負上旋]", -2500, 4000, 2200, 100)
    sidespin = st.slider("側旋 RPM [正右曲/負左曲]", -2500, 2500, 0, 100)

    st.header("🌍 3. 球場環境變數")
    altitude = st.slider("球場海拔 (公尺)", 0, 1650, stadium["alt"], 10)
    temp_c = st.slider("氣溫 (°C)", 5, 40, 25, 1)

    show_history_traj = st.checkbox("在 3D 圖疊加已儲存軌跡", value=True)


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
    crossed_wall_dist = None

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
                    crossed_wall_dist = wall_d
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
        if crossed_wall_dist is not None and curr_dist > crossed_wall_dist + 15:
            break

    traj = np.array(trajectory)
    if landing_pos is None:
        landing_pos = traj[-1]

    flight_dist = np.hypot(landing_pos[0], landing_pos[1])
    final_dist = np.hypot(traj[-1][0], traj[-1][1])
    return traj, landing_pos, flight_dist, final_dist, max_height, hit_result


traj, landing_pos, flight_dist, final_dist, max_height, hit_result = simulate_baseball(
    exit_velo_kmh, launch_angle, spray_angle, backspin, sidespin, altitude, temp_c, stadium
)

col1, col2, col3, col4 = st.columns([1.4, 1, 1, 1])
col1.metric("擊球結果", hit_result or "進行中")
col2.metric("落點/過牆距離", f"{flight_dist:.1f} m")
col3.metric("最終停留距離", f"{final_dist:.1f} m")
col4.metric("最高高度", f"{max_height:.1f} m")

if st.button("💾 儲存這球數據到比較表"):
    st.session_state.history.append({
        "球場": selected_stadium_name.split(" ")[0],
        "結果": hit_result,
        "初速(km/h)": exit_velo_kmh,
        "仰角(°)": launch_angle,
        "噴射角(°)": spray_angle,
        "飛行距離(m)": round(flight_dist, 1),
        "最高點(m)": round(max_height, 1),
        "traj": traj.copy()
    })

fig = go.Figure()

if show_history_traj:
    for idx, item in enumerate(st.session_state.history[-5:], start=1):
        ht = item["traj"]
        fig.add_trace(go.Scatter3d(
            x=ht[:, 0], y=ht[:, 1], z=ht[:, 2],
            mode='lines',
            name=f'紀錄 #{idx} ({item["初速(km/h)"]}km/h)',
            line=dict(width=2, dash='dot'),
            opacity=0.55
        ))

fig.add_trace(go.Scatter3d(
    x=traj[:, 0], y=traj[:, 1], z=traj[:, 2],
    mode='lines', name='目前球體軌跡', line=dict(color='#E63946', width=6)
))
fig.add_trace(go.Scatter3d(
    x=[landing_pos[0]], y=[landing_pos[1]], z=[landing_pos[2]],
    mode='markers', name='落點 / 過牆點',
    marker=dict(size=7, color='#FFB703', symbol='diamond')
))

lf_x = -stadium["lf"] * np.sin(np.radians(45))
lf_y = stadium["lf"] * np.cos(np.radians(45))
rf_x = stadium["rf"] * np.sin(np.radians(45))
rf_y = stadium["rf"] * np.cos(np.radians(45))

fig.add_trace(go.Scatter3d(x=[0, lf_x], y=[0, lf_y], z=[0, 0], mode='lines', name='左外野邊線', line=dict(color='gray', width=3)))
fig.add_trace(go.Scatter3d(x=[0, rf_x], y=[0, rf_y], z=[0, 0], mode='lines', name='右外野邊線', line=dict(color='gray', width=3)))

angles = np.linspace(-45, 45, 60)
wall_x, wall_y, wall_z = [], [], []
for a in angles:
    wd, wh = get_wall_info(a, stadium)
    wall_x.append(wd * np.sin(np.radians(a)))
    wall_y.append(wd * np.cos(np.radians(a)))
    wall_z.append(wh)

fig.add_trace(go.Scatter3d(x=wall_x, y=wall_y, z=wall_z, mode='lines', name='全壘打牆頂端', line=dict(color='#1D3557', width=5)))
fig.add_trace(go.Scatter3d(x=wall_x, y=wall_y, z=[0]*len(wall_x), mode='lines', name='全壘打牆底部', line=dict(color='#457B9D', width=2, dash='dash')))

base_dist = 27.43
bx = [0, base_dist*np.sin(np.radians(45)), 0, -base_dist*np.sin(np.radians(45)), 0]
by = [0, base_dist*np.cos(np.radians(45)), base_dist*np.sqrt(2), base_dist*np.cos(np.radians(45)), 0]
fig.add_trace(go.Scatter3d(x=bx, y=by, z=[0]*5, mode='lines', name='內野跑壘線', line=dict(color='#A8DADC', width=2)))

fig.update_layout(
    scene=dict(
        xaxis=dict(title='左右方向 (m)', range=[-110, 110]),
        yaxis=dict(title='中外野距離 (m)', range=[0, 150]),
        zaxis=dict(title='高度 (m)', range=[0, 50]),
        aspectmode='manual',
        aspectratio=dict(x=1.4, y=1.1, z=0.45),
        camera=dict(eye=dict(x=0, y=-1.3, z=0.6))
    ),
    margin=dict(l=0, r=0, b=0, t=20),
    height=550
)

st.plotly_chart(fig, use_container_width=True)

if st.session_state.history:
    st.subheader("📊 擊球測試紀錄表")
    df = pd.DataFrame([{k: v for k, v in row.items() if k != "traj"} for row in st.session_state.history])
    st.dataframe(df, use_container_width=True)
    c1, c2 = st.columns([1, 5])
    with c1:
        st.download_button(
            "📥 下載 CSV",
            df.to_csv(index=False).encode("utf-8-sig"),
            "stadium_sim_records.csv",
            "text/csv"
        )
    with c2:
        if st.button("🗑️ 清空紀錄"):
            st.session_state.history = []
            st.rerun()
