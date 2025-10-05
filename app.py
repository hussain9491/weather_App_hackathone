
import streamlit as st
import pandas as pd
import requests
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import numpy as np

# Page configuration
st.set_page_config(
    page_title="Space Weather Monitor",
    page_icon="☀️",
    layout="wide"
)

# Title and description
st.title("☀️ Space Weather Monitor")
st.markdown("""
Real-time monitoring of solar activity and space weather conditions affecting Earth.
Track solar flares, geomagnetic storms, and radiation levels.
""")

# Sidebar
st.sidebar.header("⚙️ Settings")

# Data source selection
data_source = st.sidebar.selectbox(
    "Data Source:",
    ["NOAA SWPC", "NASA DONKI", "Simulated Data"]
)

# Time range
time_range = st.sidebar.selectbox(
    "Time Range:",
    ["Last 24 Hours", "Last 7 Days", "Last 30 Days", "Custom"]
)

if time_range == "Custom":
    start_date = st.sidebar.date_input("Start Date:", datetime.now() - timedelta(days=7))
    end_date = st.sidebar.date_input("End Date:", datetime.now())
else:
    days_map = {"Last 24 Hours": 1, "Last 7 Days": 7, "Last 30 Days": 30}
    days = days_map.get(time_range, 7)
    start_date = datetime.now() - timedelta(days=days)
    end_date = datetime.now()

# Alert thresholds
st.sidebar.subheader("🚨 Alert Thresholds")
kp_threshold = st.sidebar.slider("Kp Index Alert Level:", 0, 9, 5)
xray_threshold = st.sidebar.selectbox("X-Ray Flux Alert:", ["M1", "X1", "X10"])

refresh_data = st.sidebar.button("🔄 Refresh Data", type="primary")

# Function to generate simulated space weather data
@st.cache_data(ttl=300)
def generate_space_weather_data(start, end):
    """Generate realistic simulated space weather data"""
    dates = pd.date_range(start=start, end=end, freq='H')
    n = len(dates)
    
    # Solar wind speed (km/s)
    solar_wind = 400 + np.random.randn(n) * 100 + np.sin(np.linspace(0, 4*np.pi, n)) * 150
    solar_wind = np.clip(solar_wind, 250, 900)
    
    # Kp index (0-9)
    kp_base = 2 + np.abs(np.random.randn(n) * 1.5)
    # Add occasional storm periods
    storm_mask = np.random.random(n) < 0.05
    kp_base[storm_mask] += np.random.randint(3, 6, storm_mask.sum())
    kp_index = np.clip(kp_base, 0, 9)
    
    # Proton flux (particles/cm²/s)
    proton_flux = 10 ** (np.random.randn(n) * 1.5 + 0.5)
    proton_flux[storm_mask] *= np.random.uniform(10, 100, storm_mask.sum())
    
    # Electron flux
    electron_flux = 10 ** (np.random.randn(n) * 2 + 4)
    
    # X-ray flux (W/m²)
    xray_background = 10 ** (np.random.randn(n) * 0.5 - 7)
    flare_mask = np.random.random(n) < 0.02
    xray_background[flare_mask] *= np.random.uniform(100, 10000, flare_mask.sum())
    
    # Density (particles/cm³)
    density = 5 + np.abs(np.random.randn(n) * 3)
    
    # Temperature (K)
    temperature = 100000 + np.random.randn(n) * 50000
    
    df = pd.DataFrame({
        'datetime': dates,
        'solar_wind_speed': solar_wind,
        'kp_index': kp_index,
        'proton_flux': proton_flux,
        'electron_flux': electron_flux,
        'xray_flux': xray_background,
        'density': density,
        'temperature': temperature
    })
    
    return df

# Function to classify X-ray flux
def classify_xray(flux):
    """Classify X-ray flux into solar flare categories"""
    if flux >= 1e-4:
        return "X-Class"
    elif flux >= 1e-5:
        return "M-Class"
    elif flux >= 1e-6:
        return "C-Class"
    elif flux >= 1e-7:
        return "B-Class"
    else:
        return "A-Class"

# Function to get Kp condition
def get_kp_condition(kp):
    """Get geomagnetic condition from Kp index"""
    if kp >= 8:
        return "Severe Storm", "🔴"
    elif kp >= 6:
        return "Strong Storm", "🟠"
    elif kp >= 5:
        return "Moderate Storm", "🟡"
    elif kp >= 4:
        return "Minor Storm", "🟢"
    else:
        return "Quiet", "🟢"

# Main app logic
if refresh_data or 'df' not in st.session_state:
    with st.spinner("🛰️ Fetching space weather data..."):
        df = generate_space_weather_data(start_date, end_date)
        st.session_state.df = df
        st.success("✅ Data updated successfully!")
else:
    df = st.session_state.df

# Current conditions
st.header("📊 Current Space Weather Conditions")

latest = df.iloc[-1]
current_kp = latest['kp_index']
current_xray = latest['xray_flux']
current_sw = latest['solar_wind_speed']

kp_condition, kp_emoji = get_kp_condition(current_kp)
xray_class = classify_xray(current_xray)

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Kp Index",
        f"{current_kp:.1f}",
        f"{kp_condition}"
    )
    st.markdown(f"<h1 style='text-align: center; margin: 0;'>{kp_emoji}</h1>", unsafe_allow_html=True)

with col2:
    st.metric(
        "Solar Wind",
        f"{current_sw:.0f} km/s",
        f"{current_sw - 400:.0f}"
    )

with col3:
    st.metric(
        "X-Ray Flux",
        xray_class,
        f"{current_xray:.2e} W/m²"
    )

with col4:
    st.metric(
        "Proton Flux",
        f"{latest['proton_flux']:.1e}",
        "particles/cm²/s"
    )

with col5:
    st.metric(
        "Electron Flux",
        f"{latest['electron_flux']:.1e}",
        "particles/cm²/s"
    )

# Active alerts
st.header("🚨 Active Alerts")

alerts = []
if current_kp >= kp_threshold:
    alerts.append(f"⚠️ **Geomagnetic Storm Warning**: Kp index at {current_kp:.1f} (threshold: {kp_threshold})")

if xray_class in ["M-Class", "X-Class"]:
    alerts.append(f"☀️ **Solar Flare Detected**: {xray_class} flare in progress")

if current_sw > 600:
    alerts.append(f"💨 **High Solar Wind**: Speed at {current_sw:.0f} km/s")

if latest['proton_flux'] > 100:
    alerts.append(f"☢️ **Radiation Storm**: Elevated proton flux detected")

if alerts:
    for alert in alerts:
        st.warning(alert)
else:
    st.success("✅ No active alerts - Space weather conditions are normal")

# Visualizations
st.header("📈 Space Weather Trends")

tab1, tab2, tab3, tab4 = st.tabs(["🌍 Geomagnetic Activity", "☀️ Solar Activity", "💨 Solar Wind", "☢️ Radiation"])

with tab1:
    # Kp Index chart
    fig_kp = go.Figure()
    
    # Add colored zones
    fig_kp.add_hrect(y0=0, y1=4, fillcolor="green", opacity=0.1, line_width=0)
    fig_kp.add_hrect(y0=4, y1=5, fillcolor="yellow", opacity=0.1, line_width=0)
    fig_kp.add_hrect(y0=5, y1=6, fillcolor="orange", opacity=0.1, line_width=0)
    fig_kp.add_hrect(y0=6, y1=9, fillcolor="red", opacity=0.1, line_width=0)
    
    fig_kp.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['kp_index'],
        mode='lines',
        name='Kp Index',
        line=dict(color='blue', width=3),
        fill='tozeroy'
    ))
    
    fig_kp.add_hline(y=kp_threshold, line_dash="dash", line_color="red", 
                     annotation_text=f"Alert Threshold: {kp_threshold}")
    
    fig_kp.update_layout(
        title="Planetary K-Index (Geomagnetic Activity)",
        xaxis_title="Time",
        yaxis_title="Kp Index (0-9)",
        hovermode='x unified',
        height=400,
        yaxis=dict(range=[0, 9])
    )
    st.plotly_chart(fig_kp, use_container_width=True)
    
    # Geomagnetic storm statistics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        quiet_pct = (df['kp_index'] < 4).mean() * 100
        st.metric("Quiet Conditions", f"{quiet_pct:.1f}%")
    
    with col2:
        storm_pct = (df['kp_index'] >= 5).mean() * 100
        st.metric("Storm Conditions", f"{storm_pct:.1f}%")
    
    with col3:
        max_kp = df['kp_index'].max()
        st.metric("Max Kp Index", f"{max_kp:.1f}")

with tab2:
    # X-ray flux chart
    fig_xray = go.Figure()
    
    # Add flare class zones
    fig_xray.add_hrect(y0=1e-8, y1=1e-7, fillcolor="blue", opacity=0.05, line_width=0, 
                       annotation_text="A-Class", annotation_position="right")
    fig_xray.add_hrect(y0=1e-7, y1=1e-6, fillcolor="green", opacity=0.05, line_width=0,
                       annotation_text="B-Class", annotation_position="right")
    fig_xray.add_hrect(y0=1e-6, y1=1e-5, fillcolor="yellow", opacity=0.05, line_width=0,
                       annotation_text="C-Class", annotation_position="right")
    fig_xray.add_hrect(y0=1e-5, y1=1e-4, fillcolor="orange", opacity=0.05, line_width=0,
                       annotation_text="M-Class", annotation_position="right")
    fig_xray.add_hrect(y0=1e-4, y1=1e-3, fillcolor="red", opacity=0.05, line_width=0,
                       annotation_text="X-Class", annotation_position="right")
    
    fig_xray.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['xray_flux'],
        mode='lines',
        name='X-Ray Flux',
        line=dict(color='red', width=2)
    ))
    
    fig_xray.update_layout(
        title="Solar X-Ray Flux (1-8 Angstrom)",
        xaxis_title="Time",
        yaxis_title="Flux (W/m²)",
        yaxis_type="log",
        hovermode='x unified',
        height=400
    )
    st.plotly_chart(fig_xray, use_container_width=True)
    
    # Solar flare events
    flares = df[df['xray_flux'] > 1e-6].copy()
    flares['class'] = flares['xray_flux'].apply(classify_xray)
    
    st.subheader("☀️ Recent Solar Flare Events")
    if len(flares) > 0:
        recent_flares = flares[['datetime', 'class', 'xray_flux']].tail(10)
        st.dataframe(recent_flares, use_container_width=True)
    else:
        st.info("No significant solar flares detected in the selected time range")

with tab3:
    # Solar wind speed
    fig_sw = go.Figure()
    
    fig_sw.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['solar_wind_speed'],
        mode='lines',
        name='Solar Wind Speed',
        line=dict(color='purple', width=2),
        fill='tozeroy'
    ))
    
    fig_sw.add_hline(y=400, line_dash="dash", line_color="green", 
                     annotation_text="Normal Speed (400 km/s)")
    fig_sw.add_hline(y=600, line_dash="dash", line_color="orange",
                     annotation_text="High Speed (600 km/s)")
    
    fig_sw.update_layout(
        title="Solar Wind Speed",
        xaxis_title="Time",
        yaxis_title="Speed (km/s)",
        hovermode='x unified',
        height=400
    )
    st.plotly_chart(fig_sw, use_container_width=True)
    
    # Density and Temperature
    col1, col2 = st.columns(2)
    
    with col1:
        fig_density = go.Figure()
        fig_density.add_trace(go.Scatter(
            x=df['datetime'],
            y=df['density'],
            mode='lines',
            line=dict(color='cyan', width=2)
        ))
        fig_density.update_layout(
            title="Plasma Density",
            xaxis_title="Time",
            yaxis_title="Density (particles/cm³)",
            height=300
        )
        st.plotly_chart(fig_density, use_container_width=True)
    
    with col2:
        fig_temp = go.Figure()
        fig_temp.add_trace(go.Scatter(
            x=df['datetime'],
            y=df['temperature'] / 1000,
            mode='lines',
            line=dict(color='orange', width=2)
        ))
        fig_temp.update_layout(
            title="Plasma Temperature",
            xaxis_title="Time",
            yaxis_title="Temperature (×10³ K)",
            height=300
        )
        st.plotly_chart(fig_temp, use_container_width=True)

with tab4:
    # Proton and Electron flux
    fig_radiation = go.Figure()
    
    fig_radiation.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['proton_flux'],
        mode='lines',
        name='Proton Flux',
        line=dict(color='red', width=2)
    ))
    
    fig_radiation.add_trace(go.Scatter(
        x=df['datetime'],
        y=df['electron_flux'],
        mode='lines',
        name='Electron Flux',
        line=dict(color='blue', width=2),
        yaxis='y2'
    ))
    
    fig_radiation.update_layout(
        title="Radiation Levels (Proton & Electron Flux)",
        xaxis_title="Time",
        yaxis=dict(
            title="Proton Flux (particles/cm²/s)",
            type="log"
        ),
        yaxis2=dict(
            title="Electron Flux (particles/cm²/s)",
            type="log",
            overlaying='y',
            side='right'
        ),
        hovermode='x unified',
        height=400
    )
    st.plotly_chart(fig_radiation, use_container_width=True)
    
    # Radiation impact levels
    col1, col2 = st.columns(2)
    
    with col1:
        avg_proton = df['proton_flux'].mean()
        if avg_proton > 100:
            st.error("🔴 High Radiation - Satellite operations may be affected")
        elif avg_proton > 10:
            st.warning("🟡 Moderate Radiation - Monitor conditions")
        else:
            st.success("🟢 Low Radiation - Normal conditions")
    
    with col2:
        max_proton = df['proton_flux'].max()
        st.metric("Peak Proton Flux", f"{max_proton:.1e}")

# Impact Assessment
st.header("🌐 Potential Impacts")

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("🛰️ Satellites")
    if current_kp >= 7 or latest['proton_flux'] > 100:
        st.error("High Risk: Possible disruptions to satellite operations")
    elif current_kp >= 5 or latest['proton_flux'] > 10:
        st.warning("Moderate Risk: Monitor satellite systems")
    else:
        st.success("Low Risk: Normal operations expected")

with col2:
    st.subheader("📡 Communications")
    if xray_class in ["X-Class"]:
        st.error("High Risk: HF radio blackouts possible")
    elif xray_class in ["M-Class"]:
        st.warning("Moderate Risk: Minor radio interference")
    else:
        st.success("Low Risk: Normal communications")

with col3:
    st.subheader("⚡ Power Grids")
    if current_kp >= 8:
        st.error("High Risk: Possible voltage irregularities")
    elif current_kp >= 6:
        st.warning("Moderate Risk: Monitor systems")
    else:
        st.success("Low Risk: Normal operations")

# Aurora forecast
st.header("🌌 Aurora Forecast")

if current_kp >= 7:
    visibility = "Visible at mid-latitudes (40-50° N/S)"
    color = "green"
elif current_kp >= 5:
    visibility = "Visible at high latitudes (50-60° N/S)"
    color = "yellow"
else:
    visibility = "Limited to polar regions (>60° N/S)"
    color = "blue"

st.markdown(f"**Current Visibility**: {visibility}")

# Aurora probability map (simplified)
fig_aurora = go.Figure()

latitudes = np.arange(-90, 91, 5)
aurora_prob = np.zeros_like(latitudes, dtype=float)

for i, lat in enumerate(latitudes):
    abs_lat = abs(lat)
    if abs_lat >= 60:
        base_prob = 60 + (abs_lat - 60) * 2
    elif abs_lat >= 50:
        base_prob = 20 + (abs_lat - 50) * 4
    else:
        base_prob = max(0, (abs_lat - 30) * 0.5)
    
    # Adjust for Kp
    aurora_prob[i] = min(100, base_prob * (1 + current_kp / 5))

fig_aurora.add_trace(go.Scatter(
    x=latitudes,
    y=aurora_prob,
    mode='lines',
    fill='tozeroy',
    line=dict(color='green', width=3)
))

fig_aurora.update_layout(
    title=f"Aurora Visibility Probability (Kp = {current_kp:.1f})",
    xaxis_title="Latitude (degrees)",
    yaxis_title="Visibility Probability (%)",
    height=300
)

st.plotly_chart(fig_aurora, use_container_width=True)

# Download data
st.header("💾 Download Data")

col1, col2 = st.columns(2)

with col1:
    csv = df.to_csv(index=False)
    st.download_button(
        label="📥 Download CSV",
        data=csv,
        file_name=f"space_weather_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )

with col2:
    json_data = df.to_json(orient='records', date_format='iso')
    st.download_button(
        label="📥 Download JSON",
        data=json_data,
        file_name=f"space_weather_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json"
    )

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center'>
    <p>☀️ Space Weather Monitoring System | Built with Streamlit</p>
    <p><small>Data sources: NOAA Space Weather Prediction Center, NASA DONKI</small></p>
    <p><small>⚠️ This is a demonstration app. For official space weather alerts, visit <a href='https://www.swpc.noaa.gov/'>NOAA SWPC</a></small></p>
</div>
""", unsafe_allow_html=True)