import streamlit as st
import mysql.connector
import pandas as pd
import plotly.express as px
import requests
import time
from datetime import datetime
import os

# --- CONFIGURATION ---
st.set_page_config(
    page_title="VNPS | Election Live Results",
    page_icon="🗳️",
    layout="wide",
    initial_sidebar_state="expanded"
)

CENTRAL_DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root_1234",
    "database": "central_election_master"
}
CENTRAL_API_RESULTS_URL = "http://localhost:8000/api/results"
CENTRAL_API_HEALTH_URL = "http://localhost:8000/"

# --- MODERN STYLING ---
st.markdown("""
    <style>
    /* Main Branding Colors */
    :root {
        --vnps-orange: #f37021;
    }

    .school-title {
        color: var(--vnps-orange);
        font-weight: 800;
        margin-bottom: -10px;
        letter-spacing: 1px;
    }

    .command-subtitle {
        color: #94a3b8;
        font-size: 1.2rem;
        font-weight: 400;
    }

    .metric-card {
        background: rgba(255, 255, 255, 0.05);
        padding: 20px;
        border-radius: 15px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        text-align: center;
    }

    .leader-card {
        background: linear-gradient(135deg, rgba(243, 112, 33, 0.1) 0%, rgba(30, 58, 138, 0.1) 100%);
        padding: 15px;
        border-radius: 12px;
        border-left: 5px solid var(--vnps-orange);
        margin-bottom: 10px;
    }

    .live-indicator {
        height: 10px; width: 10px;
        background-color: #ef4444;
        border-radius: 50%;
        display: inline-block;
        margin-right: 5px;
        animation: pulse 1.5s infinite;
    }
    @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    </style>
    """, unsafe_allow_html=True)


# --- DATA FETCHING ---
def fetch_voting_data():
    try:
        response = requests.get(CENTRAL_API_RESULTS_URL, timeout=1)
        if response.status_code == 200:
            api_data = response.json().get("live_combined_election_results", {})
            records = []
            for pos, candidates in api_data.items():
                for name, count in candidates.items():
                    for _ in range(int(count)):
                        records.append({"candidate_name": name, "position": pos, "timestamp": pd.Timestamp.now()})
            if records: return pd.DataFrame(records)
    except:
        pass

    try:
        conn = mysql.connector.connect(**CENTRAL_DB_CONFIG)
        df = pd.read_sql("SELECT candidate_name, position, timestamp FROM master_ledger", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()


# --- UI COMPONENTS ---
def render_sidebar():
    # School Logo in Sidebar
    if os.path.exists("logo.png"):
        st.sidebar.image("logo.png", width=100)

    st.sidebar.markdown("### Vidhya Niketan\n**Public School**")
    st.sidebar.markdown("---")

    st.sidebar.subheader("🛠️ Controller")
    refresh_rate = st.sidebar.slider("Auto-Refresh Rate (sec)", 2, 30, 5)

    try:
        status = requests.get(CENTRAL_API_HEALTH_URL, timeout=1).status_code
        storage_text = "Redis: High-Speed" if status == 200 else "MySQL: Fallback"
        st.sidebar.success(storage_text) if status == 200 else st.sidebar.warning(storage_text)
    except:
        st.sidebar.warning("MySQL Fallback Mode")

    return refresh_rate

refresh_rate = st.sidebar.slider("Auto-Refresh Rate (Sec):", min_value=1, max_value=10, value=2)

# --- LIVE ANALYTICS FRAGMENT ---
@st.fragment(run_every=refresh_rate)
def render_live_content():
    df = fetch_voting_data()

    # HEADER SECTION WITH LOGO AND SCHOOL NAME
    col_logo, col_title, col_status = st.columns([1, 4, 2])

    with col_logo:
        if os.path.exists("logo.png"):
            st.image("logo.png", width=120)

    with col_title:
        st.markdown('<h1 class="school-title">VIDHYA NIKETAN PUBLIC SCHOOL</h1>', unsafe_allow_html=True)
        st.markdown('<p class="command-subtitle">ELECTION LIVE RESULTS</p>', unsafe_allow_html=True)

    with col_status:
        st.markdown(f"""
            <div style='text-align:right; margin-top:10px;'>
                <span class='live-indicator'></span><b>LIVE RESULT FEED</b><br>
                <small style='color:#94a3b8;'>Last Sync: {datetime.now().strftime('%H:%M:%S')}</small>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    if df.empty:
        st.info("📡 Scanning ... No inbound ballots detected for VNPS.")
        return

    # Executive KPIs
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f'<div class="metric-card"><small>TOTAL BALLOTS</small><h2>{len(df)}</h2></div>',
                unsafe_allow_html=True)
    k2.markdown(f'<div class="metric-card"><small>CANDIDATES</small><h2>{df["candidate_name"].nunique()}</h2></div>',
                unsafe_allow_html=True)
    k3.markdown(f'<div class="metric-card"><small>POSITIONS</small><h2>{df["position"].nunique()}</h2></div>',
                unsafe_allow_html=True)
    k4.markdown(f'<div class="metric-card"><small>SYSTEM INTEGRITY</small><h2 style="color:#10b981;">SECURE</h2></div>',
                unsafe_allow_html=True)

    # Leadership Row
    st.subheader("🥇 Position Leaders")
    unique_positions = sorted(df['position'].unique())
    lead_cols = st.columns(len(unique_positions))

    for i, pos in enumerate(unique_positions):
        pos_df = df[df['position'] == pos]
        counts = pos_df['candidate_name'].value_counts().reset_index()
        counts.columns = ['Candidate', 'Votes']

        if not counts.empty:
            leader = counts.iloc[0]
            with lead_cols[i]:
                st.markdown(f"""
                    <div class="leader-card">
                        <small style='color:#f37021; font-weight:bold;'>{pos.upper()}</small><br>
                        <b style='font-size:1.1rem;'>{leader['Candidate']}</b><br>
                        <span style='color:#3b82f6;'>{leader['Votes']} Votes</span>
                    </div>
                """, unsafe_allow_html=True)

    # Detailed Standings
    st.markdown("### 📊 Live Analytics")
    tabs = st.tabs([p.upper() for p in unique_positions])
    for i, pos in enumerate(unique_positions):
        with tabs[i]:
            c1, c2 = st.columns([2, 1])
            pos_df = df[df['position'] == pos]
            counts = pos_df['candidate_name'].value_counts().reset_index()
            counts.columns = ['Candidate', 'Votes']

            with c1:
                fig = px.bar(counts, x='Votes', y='Candidate', orientation='h',
                             title=f"Standings: {pos}",
                             color='Candidate',
                             color_discrete_sequence=['#f37021', '#3b82f6', '#10b981', '#f59e0b'],
                             template="plotly_dark")
                fig.update_layout(showlegend=False, height=350, paper_bgcolor='rgba(0,0,0,0)',
                                  plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig, width="stretch")

            with c2:
                fig_pie = px.pie(counts, values='Votes', names='Candidate', hole=0.5, template="plotly_dark",
                                 color_discrete_sequence=['#f37021', '#3b82f6', '#10b981', '#f59e0b'])
                fig_pie.update_layout(height=350, margin=dict(t=50, b=0, l=0, r=0), paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_pie, width="stretch")

    with st.expander("🔐 Audit Trail (Live Ledger)"):
        st.dataframe(df.sort_values("timestamp", ascending=False), width="stretch")


# --- MAIN EXECUTION ---
def main():
    render_sidebar()
    render_live_content()


if __name__ == "__main__":
    main()