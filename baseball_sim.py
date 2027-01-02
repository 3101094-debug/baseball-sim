import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="3D 捕手配球模擬遊戲", page_icon="🧤", layout="wide")
st.title("🧤 3D 捕手配球模擬遊戲")

PITCH_SPECS = {
    "四縫線直球": {"velo": 152, "dx": 0.00, "dz": 0.00, "whiff_bonus": 0.08, "color": "#38BDF8"},
    "滑球": {"velo": 138, "dx": -0.36, "dz": -0.08, "whiff_bonus": 0.18, "color": "#F59E0B"},
    "曲球": {"velo": 124, "dx": -0.14, "dz": -0.34, "whiff_bonus": 0.20, "color": "#A78BFA"},
    "變速球": {"velo": 134, "dx": -0.22, "dz": -0.16, "whiff_bonus": 0.15, "color": "#34D399"},
}

ZONES = [
    ("高角內", -0.45, 1.48), ("高角中", 0.00, 1.48), ("高角外", 0.45, 1.48),
    ("腰帶內", -0.45, 1.05), ("紅中",   0.00, 1.05), ("腰帶外", 0.45, 1.05),
    ("低角內", -0.45, 0.62), ("低角中", 0.00, 0.62), ("低角外", 0.45, 0.62),
]

for key, val in [
    ("zone_idx", 8),
    ("pitch_type", "四縫線直球"),
    ("side", "右打"),
    ("balls", 0),
    ("strikes", 0),
    ("outs", 0),
    ("runs", 0),
    ("pitches", 0),
    ("whiffs", 0),
    ("last_msg", "請先在九宮格選落點、挑球種，再按「暗號投出」。"),
    ("last_traj", None),
    ("logs", []),
]:
    if key not in st.session_state:
        st.session_state[key] = val

c_left, c_right = st.columns([1.15, 1.85])

with c_left:
    st.subheader("🎯 九宮格暗號落點")
    for row in range(3):
        cols = st.columns(3)
        for col in range(3):
            idx = row * 3 + col
            label = ZONES[idx][0]
            prefix = "✅ " if st.session_state.zone_idx == idx else ""
            if cols[col].button(f"{prefix}{label}", key=f"z_{idx}", use_container_width=True):
                st.session_state.zone_idx = idx
                st.rerun()

    st.subheader("⚾ 球種與打者")
    st.session_state.pitch_type = st.selectbox("選擇球種", list(PITCH_SPECS.keys()), index=list(PITCH_SPECS.keys()).index(st.session_state.pitch_type))
    st.session_state.side = st.radio("打者慣用", ["右打", "左打"], horizontal=True, index=0 if st.session_state.side == "右打" else 1)

    b1, b2 = st.columns(2)
    if b1.button("🧤 暗號投出", type="primary", use_container_width=True):
        rng = np.random.default_rng()
        spec = PITCH_SPECS[st.session_state.pitch_type]
        z_label, zx, zz = ZONES[st.session_state.zone_idx]
        side_sign = 1.0 if st.session_state.side == "右打" else -1.0

        velo = float(spec["velo"] + rng.normal(0, 2.2))
        end_x = float(np.clip(zx + spec["dx"] * side_sign + rng.normal(0, 0.08), -0.95, 0.95))
        end_z = float(np.clip(zz + spec["dz"] + rng.normal(0, 0.08), 0.25, 1.85))

        t = np.linspace(0, 1, 20)
        px = (0.15 * side_sign) * (1 - t) + end_x * t + spec["dx"] * side_sign * (t ** 2) * 0.35
        py = 18.44 * (1 - t)
        pz = 1.78 * (1 - t) + end_z * t + spec["dz"] * (t ** 2) * 0.35
        pitch_xyz = np.column_stack([px, py, pz])

        st.session_state.pitches += 1
        is_middle = st.session_state.zone_idx in (1, 4) and st.session_state.pitch_type == "四縫線直球"
        swings = rng.random() < (0.86 if is_middle else 0.56)

        hit_xyz = None
        if not swings:
            in_zone = abs(end_x) <= 0.55 and 0.48 <= end_z <= 1.56
            if in_zone:
                st.session_state.strikes += 1
                st.session_state.whiffs += 1
                outcome = "好球進壘（看球）"
            else:
                st.session_state.balls += 1
                outcome = "壞球吊中"
        elif rng.random() < (0.08 if is_middle else 0.24) + spec["whiff_bonus"]:
            st.session_state.strikes += 1
            st.session_state.whiffs += 1
            outcome = "揮空好球"
        else:
            ev = (158 if is_middle else 124) + rng.normal(0, 10)
            la = (28 if is_middle else 14) + rng.normal(0, 7)
            sa = side_sign * rng.uniform(-25, 35)
            v_ms = ev / 3.6
            ht = np.linspace(0, 2.4, 30)
            hx = v_ms * np.cos(np.radians(la)) * np.sin(np.radians(sa)) * ht
            hy = v_ms * np.cos(np.radians(la)) * np.cos(np.radians(sa)) * ht
            hz = np.maximum(0.0, end_z + v_ms * np.sin(np.radians(la)) * ht - 0.5 * 9.81 * (ht ** 2))
            hit_xyz = np.column_stack([hx, hy, hz])
            dist = float(np.hypot(hx[-1], hy[-1]))
            if dist >= 112 and np.max(hz) >= 3.6:
                st.session_state.runs += 1
                st.session_state.balls = st.session_state.strikes = 0
                outcome = f"被扛出全壘打 ({dist:.0f}m)"
            elif dist >= 65:
                st.session_state.runs += 1
                st.session_state.balls = st.session_state.strikes = 0
                outcome = f"外野安打 ({dist:.0f}m)"
            else:
                st.session_state.outs += 1
                st.session_state.whiffs += 1
                st.session_state.balls = st.session_state.strikes = 0
                outcome = "守備抓到出局"

        if st.session_state.strikes >= 3:
            st.session_state.outs += 1
            st.session_state.whiffs += 1
            st.session_state.balls = st.session_state.strikes = 0
            outcome += " → 三振出局 (K)"
        elif st.session_state.balls >= 4:
            st.session_state.balls = st.session_state.strikes = 0
            outcome += " → 四壞保送 (BB)"

        if st.session_state.outs >= 3:
            outcome += f"｜半局結束（失 {st.session_state.runs} 分）"
            st.session_state.outs = st.session_state.balls = st.session_state.strikes = 0

        st.session_state.last_msg = f"{z_label}｜{st.session_state.pitch_type} {velo:.1f} km/h → {outcome}"
        st.session_state.last_traj = (pitch_xyz, hit_xyz, (end_x, 0.0, end_z))
        st.session_state.logs.append({
            "球數": st.session_state.pitches,
            "暗號": z_label,
            "球種": st.session_state.pitch_type,
            "球速": round(velo, 1),
            "結果": outcome,
        })
        st.rerun()

    if b2.button("🔄 重開半局", use_container_width=True):
        st.session_state.balls = st.session_state.strikes = st.session_state.outs = st.session_state.runs = 0
        st.session_state.pitches = st.session_state.whiffs = 0
        st.session_state.last_traj = None
        st.session_state.logs = []
        st.session_state.last_msg = "新半局開始！請下達配球暗號。"
        st.rerun()

with c_right:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("球數", f"{st.session_state.balls}-{st.session_state.strikes}")
    m2.metric("出局", st.session_state.outs)
    m3.metric("失分", st.session_state.runs)
    rate = round(st.session_state.whiffs / st.session_state.pitches * 100) if st.session_state.pitches else 0
    m4.metric("壓制率", f"{rate}%")

    st.info(st.session_state.last_msg)

    fig = go.Figure()
    angles = np.linspace(-45, 45, 36)
    wx = 112 * np.sin(np.radians(angles))
    wy = 112 * np.cos(np.radians(angles))
    fig.add_trace(go.Scatter3d(x=np.append(wx, 0), y=np.append(wy, 0), z=np.zeros(len(wx) + 1), mode="lines", name="界外線", line=dict(color="#16A34A", width=4)))

    _, zx, zz = ZONES[st.session_state.zone_idx]
    fig.add_trace(go.Scatter3d(x=[zx], y=[0.0], z=[zz], mode="markers", name="手套暗號", marker=dict(size=10, color="#22C55E", symbol="diamond")))

    if st.session_state.last_traj is not None:
        p_xyz, h_xyz, end_xyz = st.session_state.last_traj
        fig.add_trace(go.Scatter3d(x=p_xyz[:, 0], y=p_xyz[:, 1], z=p_xyz[:, 2], mode="lines+markers", name="投球軌跡", line=dict(color="#0284C7", width=5), marker=dict(size=3)))
        fig.add_trace(go.Scatter3d(x=[end_xyz[0]], y=[end_xyz[1]], z=[end_xyz[2]], mode="markers", name="進壘點", marker=dict(size=8, color="#FACC15")))
        if h_xyz is not None:
            fig.add_trace(go.Scatter3d(x=h_xyz[:, 0], y=h_xyz[:, 1], z=h_xyz[:, 2], mode="lines", name="擊球軌跡", line=dict(color="#EF4444", width=6)))

    fig.update_layout(
        height=440,
        margin=dict(l=0, r=0, t=10, b=0),
        scene=dict(
            xaxis=dict(title="左右 (m)", range=[-70, 70]),
            yaxis=dict(title="距離 (m)", range=[-6, 125]),
            zaxis=dict(title="高度 (m)", range=[0, 35]),
            camera=dict(eye=dict(x=0.0, y=-0.22, z=0.14), center=dict(x=0.0, y=0.6, z=0.05)),
        ),
    )
    st.plotly_chart(fig, use_container_width=True)

if st.session_state.logs:
    st.subheader("📋 配球紀錄")
    st.dataframe(pd.DataFrame(st.session_state.logs), use_container_width=True)
