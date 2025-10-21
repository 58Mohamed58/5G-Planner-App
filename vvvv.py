# -- coding: utf-8 --
import streamlit as st
import math
import random
import plotly.express as px
import pandas as pd

# 1. PAGE CONFIGURATION
st.set_page_config(
    page_title="Pro-Grade 5G Planner",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. CUSTOM CSS - New Professional Theme
st.markdown("""
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    /* Hide Streamlit Elements */
    #MainMenu, footer, header {visibility: hidden;}

    /* Global Styles */
    html, body, [class*="st-"] {
        font-family: 'Inter', sans-serif;
        background-color: #0B1120;
        color: #E0E7FF;
    }

    /* Main Title */
    .app-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #FFFFFF;
        text-align: center;
        margin-top: -20px;
        margin-bottom: 2rem;
    }

    /* Section Headers */
    .step-header {
        font-size: 1.3rem;
        font-weight: 600;
        color: #C7D2FE;
        padding-bottom: 10px;
        border-bottom: 2px solid #3730A3;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
    }
    .step-header i {
        margin-right: 12px;
        font-size: 1.5rem;
    }

    /* Column containers */
    [data-testid="stVerticalBlock"] > div > div {
        background-color: #1E293B;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #334155;
    }

    /* Metric Cards */
    [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 2.2rem !important;
        font-weight: 700 !important;
    }
    [data-testid="stMetricLabel"] {
        color: #A5B4FC !important;
        font-weight: 500 !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab"] {
        font-size: 1rem;
        font-weight: 600;
        background-color: #1E293B;
        border-radius: 8px;
        margin: 0 5px;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        background-color: #4338CA;
    }
</style>
""", unsafe_allow_html=True)

# --- FUNCTIONS ---

def calculate_mapl(tx_p, tx_g, rx_g, cable_l, pen_l, fol_l, body_l, int_m, rain_m, shadow_m, nf, sinr, bw_mhz):
    try:
        total_gains = tx_g + rx_g
        total_losses = cable_l + pen_l + fol_l + body_l
        total_margins = int_m + rain_m + shadow_m
        bandwidth_hz = bw_mhz * 1e6
        thermal_noise = -174 + 10 * math.log10(bandwidth_hz)
        receiver_sensitivity = thermal_noise + nf + sinr
        mapl_calc = tx_p + total_gains - total_losses - total_margins - receiver_sensitivity
        return mapl_calc, {
            "tx_power": tx_p,
            "tx_gain": tx_g,
            "rx_gain": rx_g,
            "cable_loss": cable_l,
            "penetration_loss": pen_l,
            "foliage_loss": fol_l,
            "body_loss": body_l,
            "interference_margin": int_m,
            "rain_margin": rain_m,
            "shadow_margin": shadow_m,
            "noise_figure": nf,
            "required_sinr": sinr,
            "thermal_noise": thermal_noise,
            "receiver_sensitivity": receiver_sensitivity,
            "mapl": mapl_calc
        }
    except Exception:
        return 140, {}

def prop_model(d_m, f_ghz, model_name):
    d_km = max(d_m / 1000.0, 0.001)
    try:
        if model_name == "3GPP UMi-Street Canyon":
            p_los = min(18 / d_km, 1) * (1 - math.exp(-d_km / 36)) + math.exp(-d_km / 36)
            if random.random() < p_los:
                return 32.4 + 21 * math.log10(d_m) + 20 * math.log10(f_ghz)
            else:
                return 22.4 + 35.3 * math.log10(d_m) + 21.3 * math.log10(f_ghz)
        else:
            p_los = min(18 / d_km, 1) * (1 - math.exp(-d_km / 63)) + math.exp(-d_km / 63)
            if random.random() < p_los:
                return 28 + 22 * math.log10(d_m) + 20 * math.log10(f_ghz)
            else:
                return 13.54 + 39.08 * math.log10(d_m) + 20 * math.log10(f_ghz)
    except Exception:
        return 9999

def find_radius_for_mapl(target_mapl, f_ghz, model_name):
    low_m, high_m = 1.0, 5000.0
    for _ in range(40):
        mid = (low_m + high_m) / 2
        if prop_model(mid, f_ghz, model_name) > target_mapl:
            high_m = mid
        else:
            low_m = mid
    return low_m / 1000.0

def calculate_sites(radius_km, area_km2, ant_type, bw_mhz, scs_khz, mod_ord, layers, util, ovrhd, dl_ratio, demand_mbps):
    area_factor = 1.948 if ant_type == "Directive (3-Sector)" else 2.598
    site_coverage_area_km2 = area_factor * (radius_km ** 2)
    num_sites_coverage = math.ceil(area_km2 / site_coverage_area_km2) if site_coverage_area_km2 > 0 else 9999

    sectors = 3 if ant_type == "Directive (3-Sector)" else 1
    denom = (12 * scs_khz * 1000)
    n_rb_effective = (bw_mhz * 1e6 / denom) * 0.92 if denom > 0 else 0

    slots_per_sec = (scs_khz / 15) * 1000
    bps_per_sector = n_rb_effective * 12 * 14 * (slots_per_sec / 1000) * mod_ord * layers
    effective_bps = bps_per_sector * util * (1 - ovrhd) * dl_ratio
    site_throughput_mbps = (effective_bps * sectors) / 1e6 if effective_bps > 0 else 0
    num_sites_capacity = math.ceil(demand_mbps / site_throughput_mbps) if site_throughput_mbps > 0 else 9999
    return num_sites_coverage, num_sites_capacity, site_throughput_mbps, radius_km

# --- UI ---
st.markdown('<h1 class="app-header">Pro-Grade 5G Network Planner</h1>', unsafe_allow_html=True)
st.markdown("---")

# INPUTS
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown('<div class="step-header"><i class="fa-solid fa-map-location-dot"></i> Step 1: Area & Demand</div>', unsafe_allow_html=True)
    area_km2 = st.number_input("Area Size (km²)", 0.1, value=1.0, step=0.1)
    population = st.number_input("Population in Area", 0, value=20000, step=1000)
    penetration_rate = st.slider("5G Penetration Rate (%)", 0, 100, 35)
    peak_area_traffic_mbps = st.number_input("Peak Area Traffic (Mbps)", 0.0, value=500.0, step=10.0)

with col2:
    st.markdown('<div class="step-header"><i class="fa-solid fa-tower-cell"></i> Step 2: RF & Capacity</div>', unsafe_allow_html=True)
    band_option = st.selectbox("Frequency Band", ["Mid-Band (3.5 GHz)", "Low-Band (700 MHz)", "mmWave (28 GHz)"])
    antenna_type = st.selectbox("Antenna Type", ["Directive (3-Sector)", "Omni (1-Sector)"])
    bandwidth_mhz = int(st.selectbox("Channel Bandwidth (MHz)", [10, 20, 40, 60, 80, 100, 200, 400], index=4))
    mimo_layers = st.slider("MIMO Layers", 1, 16, 4)

with col3:
    st.markdown('<div class="step-header"><i class="fa-solid fa-sliders"></i> Step 3: Technical Details</div>', unsafe_allow_html=True)
    propagation_model = st.selectbox("Propagation Model", ["3GPP UMi-Street Canyon", "3GPP UMa"])
    use_custom_mapl = st.checkbox("Set Custom MAPL", False)
    if use_custom_mapl:
        mapl = st.number_input("Custom MAPL (dB)", 80.0, 200.0, 140.0, 0.1)
    else:
        required_sinr = st.slider("Required SINR (dB)", -5, 30, 5)
        tx_power = st.number_input("Tx Power (dBm)", value=46)

# --- DEFAULTS ---
downlink_ratio = 0.80
scs_khz = 30
mod_order = 6
utilization = 0.75
overhead = 0.20
tx_gain, cable_loss, penetration_loss, foliage_loss, body_loss = 17, 2, 10, 5, 3
interference_margin, rain_margin, shadow_margin, rx_gain, noise_figure = 3, 1, 8, 0, 7

# --- CALCULATIONS ---
if "Low-Band" in band_option:
    freq_mhz = 700
elif "Mid-Band" in band_option:
    freq_mhz = 3500
else:
    freq_mhz = 28000

freq_ghz = freq_mhz / 1000

if not use_custom_mapl:
    mapl, _ = calculate_mapl(tx_power, tx_gain, rx_gain, cable_loss, penetration_loss,
                             foliage_loss, body_loss, interference_margin, rain_margin,
                             shadow_margin, noise_figure, required_sinr, bandwidth_mhz)

coverage_radius_km = find_radius_for_mapl(mapl, freq_ghz, propagation_model)
num_sites_coverage, num_sites_capacity, site_throughput_mbps, _ = calculate_sites(
    coverage_radius_km, area_km2, antenna_type, bandwidth_mhz, scs_khz, mod_order,
    mimo_layers, utilization, overhead, downlink_ratio, peak_area_traffic_mbps)

total_sites_required = 0 if max(num_sites_coverage, num_sites_capacity) == 9999 else max(num_sites_coverage, num_sites_capacity)
active_users = population * (penetration_rate / 100)
cost_estimate = total_sites_required * 180000

# --- RESULTS ---
st.markdown("---")
st.markdown('<h2 style="text-align: center;">Results Dashboard</h2>', unsafe_allow_html=True)

res_col1, res_col2, res_col3 = st.columns(3)
with res_col1:
    res_col1.metric("Total Sites Required", f"{total_sites_required}", f"Driven by {'Capacity' if num_sites_capacity > num_sites_coverage else 'Coverage'}")
with res_col2:
    res_col2.metric("Est. Deployment Cost", f"${cost_estimate:,.0f}")
with res_col3:
    res_col3.metric("Total Network Capacity", f"{total_sites_required * site_throughput_mbps:,.0f} Mbps")

st.markdown("<br>", unsafe_allow_html=True)

chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.markdown("##### Site Requirement Breakdown")
    df_chart = pd.DataFrame([
        {'type': 'Coverage-Driven', 'value': num_sites_coverage},
        {'type': 'Capacity-Driven', 'value': num_sites_capacity}
    ])
    fig_donut = px.pie(df_chart, names='type', values='value', hole=0.6,
                       color_discrete_map={'Coverage-Driven': '#818CF8', 'Capacity-Driven': '#34D399'})
    fig_donut.update_layout(showlegend=True, plot_bgcolor='rgba(0,0,0,0)',
                            paper_bgcolor='rgba(0,0,0,0)', font_color='#e2e8f0')
    st.plotly_chart(fig_donut, use_container_width=True)

with chart_col2:
    st.markdown("##### What-if: Capacity vs. Bandwidth")
    bw_options = [10, 20, 40, 60, 80, 100, 200, 400]
    capacity_results = [calculate_sites(coverage_radius_km, area_km2, antenna_type, bw, scs_khz, mod_order,
                                        mimo_layers, utilization, overhead, downlink_ratio,
                                        peak_area_traffic_mbps)[2] for bw in bw_options]
    df_whatif = pd.DataFrame({"Bandwidth (MHz)": bw_options, "Site Throughput (Mbps)": capacity_results})
    fig_line = px.line(df_whatif, x="Bandwidth (MHz)", y="Site Throughput (Mbps)", markers=True)
    fig_line.update_traces(line=dict(color='#4ADE80', width=3), marker=dict(size=8, color='#A5B4FC'))
    fig_line.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                           font_color='#e2e8f0', xaxis_gridcolor='#334155', yaxis_gridcolor='#334155')
    st.plotly_chart(fig_line, use_container_width=True)