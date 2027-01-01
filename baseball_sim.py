import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="棒球擊球物理模擬器", layout="wide")
st.title("⚾ 棒球擊球 3D 物理模擬器 (含圍牆判定與紀錄儲存)")

# --- 初始化 Session State 用來儲存擊球紀錄 ---
if "history" not in st.session_state:
    st.session_state.history = []

# --- 側邊欄：物理參數設定 ---
st.sidebar.header("1. 擊球初始條件")
ev_kmh = st.sidebar.slider("擊球初速 (km/h)", 80, 195, 165)
launch_angle = st.sidebar.slider("仰角 Launch Angle (°)", -20, 60, 28)
spray_angle = st.sidebar.slider("噴射角 Spray Angle (°) [負左/正右]", -45, 45, 0)

st.sidebar.header("2. 球體自轉 (Spin)")
backspin_rpm = st.sidebar.slider("下旋/上旋 RPM [正下旋/負上旋]", -3000, 3500, 2200)
sidespin_rpm = st.sidebar.slider("側旋 RPM [正右曲/負左曲]", -2500, 2500, 0)

st.sidebar.header("3. 球場環境變數")
altitude = st.sidebar.slider("球場海拔 (公尺)", 0, 2000, 0)
wind_speed_kmh = st.sidebar.slider("風速 (km/h)", 0, 50, 10)
wind_dir = st.sidebar.slider("風向 (°) [0順風 / 180逆風 / 90右吹]", 0, 360, 0)

st.sidebar.header("4. 場地表面材質")
surface = st.sidebar.selectbox("地面材質", ["天然草皮 (較軟/高阻力)", "紅土內野 (較硬/高彈跳)", "人工草皮 (高彈跳/低阻力)"])

# --- 物理常數與環境計算 ---
m, r = 0.145, 0.0366
A = np.pi * r**2
g = 9.81
wall_height = 3.0 # 全壘打牆高度 3 公尺

rho = 1.225 * np.exp(-altitude / 8500.0)
wind_v = wind_speed_kmh / 3.6
wind_rad = np.radians(wind_dir)
v_wind = np.array([wind_v * np.sin(wind_rad), wind_v * np.cos(wind_rad), 0.0])

if "天然草皮" in surface:
    cor, mu = 0.45, 0.55
elif "紅土" in surface:
    cor, mu = 0.62, 0.35
else:
    cor, mu = 0.65, 0.25

# --- 初始速度與角速度向量 ---
v0 = ev_kmh / 3.6
theta = np.radians(launch_angle)
phi = np.radians(spray_angle)

vel = np.array([
    v0 * np.cos(theta) * np.sin(phi),
    v0 * np.cos(theta) * np.cos(phi),
    v0 * np.sin(theta)
])
pos = np.array([0.0, 0.0, 1.0])
omega = np.array([-backspin_rpm * 2 * np.pi / 60.0, 0.0, -sidespin_rpm * 2 * np.pi / 60.0])

# --- 數值模擬主迴圈 ---
dt = 0.005
trajectory = [pos.copy()]
bounce_points = []
flight_distance = 0.0
max_height = 1.0
bounced = False
hit_result = "界內球 (In Play)"
hit_wall = False

def get_wall_distance(x, y):
    angle = np.arctan2(x, y) # 計算目前角度 (-pi/4 ~ pi/4)
    return 100.0 + 22.0 * np.cos(2 * angle)

for _ in range(4000):
    v_rel = vel - v_wind
    speed_rel = np.linalg.norm(v_rel)
    
    Cd = 0.33
    spin_factor = (np.linalg.norm(omega) * r) / (speed_rel + 1e-6)
    Cl = min(0.32, 1.2 * spin_factor)
    
    F_g = np.array([0.0, 0.0, -m * g])
    F_d = -0.5 * rho * A * Cd * speed_rel * v_rel
    
    if np.linalg.norm(omega) > 0 and speed_rel > 0:
        magnus_dir = np.cross(omega, v_rel)
        magnus_dir /= (np.linalg.norm(magnus_dir) + 1e-6)
        F_m = 0.5 * rho * A * Cl * (speed_rel**2) * magnus_dir
    else:
        F_m = np.array([0.0, 0.0, 0.0])
        
    acc = (F_g + F_d + F_m) / m
    vel += acc * dt
    pos += vel * dt
    
    if pos[2] > max_height:
        max_height = pos[2]

    curr_dist = np.hypot(pos[0], pos[1])
    curr_angle = np.arctan2(pos[0], pos[1])

    # --- 1. 界外球判定 ---
    if abs(curr_angle) > np.pi / 4 and not bounced and hit_result == "界內球 (In Play)":
        hit_result = "界外球 (Foul)"

    # --- 2. 全壘打牆判定 (僅在界內角度範圍內檢查) ---
    if abs(curr_angle) <= np.pi / 4 and not hit_wall:
        wall_dist = get_wall_distance(pos[0], pos[1])
        if curr_dist >= wall_dist:
            if not bounced and pos[2] > wall_height:
                # 沒落地且高度大於圍牆 -> 全壘打！
                hit_result = "全壘打 (Home Run) 🎉"
                flight_distance = curr_dist
                trajectory.append(pos.copy())
                break # 直接結束模擬，不再算地上彈跳
            else:
                # 撞到牆壁反彈回場內 (場內安打/二壘安打)
                hit_wall = True
                hit_result = "撞牆反彈 (Off the Wall)"
                # 簡化牆面反彈：徑向速度反轉並衰減
                radial_dir = np.array([pos[0], pos[1], 0.0]) / curr_dist
                v_radial = np.dot(vel, radial_dir)
                if v_radial > 0:
                    vel -= 1.5 * v_radial * radial_dir # 0.5 彈性係數反彈

    # --- 3. 落地彈跳物理判定 ---
    if pos[2] <= r and vel[2] < 0:
        pos[2] = r
        if not bounced:
            flight_distance = curr_dist
            bounced = True
        bounce_points.append(pos.copy())
        
        vel[2] = -vel[2] * cor
        spin_kick = omega[0] * r * 0.25 
        vel[0] *= (1 - mu * 0.4)
        vel[1] = vel[1] * (1 - mu * 0.4) + spin_kick
        omega *= 0.5
        
    trajectory.append(pos.copy())
    
    if bounced and pos[2] <= r + 0.01 and np.linalg.norm(vel) < 0.8:
        break

traj = np.array(trajectory)
total_distance = np.hypot(traj[-1, 0], traj[-1, 1])

# --- 數據儀表板與儲存按鈕 ---
col1, col2, col3, col4, col5 = st.columns([1.5, 1, 1, 1, 1])
col1.metric("擊球結果", hit_result)
col2.metric("過牆/落點距離", f"{flight_distance:.1f} m")
col3.metric("最終停留距離", f"{total_distance:.1f} m")
col4.metric("最高高度", f"{max_height:.1f} m")

with col5:
    st.write("") # 對齊排版用
    if st.button("💾 儲存這顆球", use_container_width=True):
        st.session_state.history.append({
            "擊球結果": hit_result,
            "初速(km/h)": ev_kmh,
            "仰角(°)": launch_angle,
            "噴射角(°)": spray_angle,
            "上下旋(RPM)": backspin_rpm,
            "海拔(m)": altitude,
            "風速(km/h)": wind_speed_kmh,
            "飛行距離(m)": round(flight_distance, 1),
            "總距離(m)": round(total_distance, 1),
            "最高高度(m)": round(max_height, 1),
            "彈跳次數": len(bounce_points)
        })
        st.toast("已儲存至下方紀錄表！")

# --- 繪製 3D 球場與軌跡 ---
fig = go.Figure()

fig.add_trace(go.Scatter3d(
    x=traj[:, 0], y=traj[:, 1], z=traj[:, 2],
    mode='lines', line=dict(color='red', width=5), name='球體軌跡'
))

if bounce_points:
    bp = np.array(bounce_points)
    fig.add_trace(go.Scatter3d(
        x=bp[:, 0], y=bp[:, 1], z=bp[:, 2],
        mode='markers', marker=dict(size=6, color='yellow', line=dict(color='black', width=1)),
        name='彈跳落點'
    ))

# 繪製邊線與全壘打牆 (加上牆面網格視覺效果)
fence_angles = np.linspace(-np.pi/4, np.pi/4, 50)
fence_dist = 100 + 22 * np.cos(2 * fence_angles)
fx = fence_dist * np.sin(fence_angles)
fy = fence_dist * np.cos(fence_angles)

fig.add_trace(go.Scatter3d(x=[0, fx[0]], y=[0, fy[0]], z=[0, 0], mode='lines', line=dict(color='green', width=3), name='左外野邊線'))
fig.add_trace(go.Scatter3d(x=[0, fx[-1]], y=[0, fy[-1]], z=[0, 0], mode='lines', line=dict(color='green', width=3), name='右外野邊線'))
fig.add_trace(go.Scatter3d(x=fx, y=fy, z=np.full_like(fx, wall_height), mode='lines', line=dict(color='blue', width=4), name='全壘打牆頂端'))
fig.add_trace(go.Scatter3d(x=fx, y=fy, z=np.zeros_like(fx), mode='lines', line=dict(color='blue', width=2, dash='dash'), name='全壘打牆底部'))

fig.update_layout(
    scene=dict(
        xaxis=dict(title='左右位置 (m)', range=[-90, 90]),
        yaxis=dict(title='中外野深度 (m)', range=[0, 150]),
        zaxis=dict(title='高度 (m)', range=[0, 50]),
        aspectmode='manual',
        aspectratio=dict(x=1.2, y=1.5, z=0.5)
    ),
    height=550,
    margin=dict(l=0, r=0, b=0, t=10)
)

st.plotly_chart(fig, use_container_width=True)

# --- 顯示已儲存的歷史紀錄與匯出按鈕 ---
if st.session_state.history:
    st.subheader("📋 已儲存的擊球模擬紀錄")
    df_history = pd.DataFrame(st.session_state.history)
    st.dataframe(df_history, use_container_width=True)
    
    c1, c2 = st.columns([1, 5])
    with c1:
        csv = df_history.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 下載 CSV 報表",
            data=csv,
            file_name="baseball_sim_records.csv",
            mime="text/csv"
        )
    with c2:
        if st.button("🗑️ 清空紀錄"):
            st.session_state.history = []
            st.rerun()