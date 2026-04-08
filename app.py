import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Optimizing Hospital Operations and Revenue Using Interactive Healthcare Analytics Dashboard", page_icon="🏥",
                   layout="wide", initial_sidebar_state="expanded")

# ════════════════════════════ CSS ════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
*{box-sizing:border-box;margin:0;padding:0;}
html,body,[class*="css"]{font-family:'Inter',sans-serif!important;}
.stApp{
  background:
    radial-gradient(ellipse 80% 50% at 15% -5%,rgba(99,102,241,.1) 0%,transparent 55%),
    linear-gradient(170deg,#05050f 0%,#0a0a1a 45%,#080812 100%) !important;
  min-height:100vh;
}
#MainMenu,footer,header{visibility:hidden!important;}
.block-container{padding:0 1.2rem 2rem !important;max-width:1600px !important;margin:0 auto !important;}

/* Hero & Chips */
.hero{text-align:center;padding:1.5rem 1rem .5rem;}
.hero h1{font-size:32px;font-weight:900;background:linear-gradient(135deg,#818cf8,#a78bfa,#c084fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.hero p{font-size:12px;color:#64748b;letter-spacing:1px;text-transform:uppercase;}
.chip-bar{display:flex;align-items:center;gap:7px;padding:9px 15px;margin:.5rem 0;background:rgba(10,10,26,.75);border:1px solid rgba(99,102,241,.2);border-radius:12px;}
.chip{display:inline-flex;gap:5px;background:rgba(99,102,241,.2);border:1px solid rgba(129,140,248,.4);border-radius:100px;padding:3px 11px;font-size:11px;font-weight:700;color:#c4b5fd;}
.chip em{color:#64748b;font-style:normal;font-weight:400;}

/* KPI Cards */
.kpi-row{display:grid;grid-template-columns:repeat(5,1fr);gap:11px;margin:1rem 0;}
.kpi{background:rgba(14,14,35,.75);border:1px solid rgba(99,102,241,.2);border-radius:14px;padding:15px;text-align:center;position:relative;overflow:hidden;transition:transform .2s;}
.kpi::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;background:var(--kg);}
.kpi:hover{transform:translateY(-3px);border-color:rgba(129,140,248,.4);}
.kpi-val{font-size:24px;font-weight:800;background:var(--kg);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:4px 0;}
.kpi-lbl{font-size:10px;color:#64748b;text-transform:uppercase;letter-spacing:1px;font-weight:600;}

/* Charts */
.sh{font-size:14px;font-weight:700;color:#e2e8f0;margin:1rem 0 .5rem;display:flex;align-items:center;gap:8px;}
.sh::after{content:'';flex:1;height:1px;background:linear-gradient(90deg,rgba(99,102,241,.2),transparent);}
div[data-testid="stPlotlyChart"]>div{border-radius:12px!important;overflow:hidden!important;border:1px solid rgba(99,102,241,.1);}
.hint{font-size:10px;color:#475569;text-align:center;margin-top:2px;font-style:italic;}
</style>
""", unsafe_allow_html=True)

# ════════════════════════════ DATA LOAD ══════════════════════════
@st.cache_data(show_spinner="⏳ Loading records…")
def load():
    # Use relative path so it works everywhere (Local + GitHub + Cloud)
    df = pd.read_csv("healthcare_dataset_dva.csv")
    df['Date of Admission'] = pd.to_datetime(df['Date of Admission'], errors='coerce')
    df['Discharge Date']    = pd.to_datetime(df['Discharge Date'],    errors='coerce')
    df['Billing Amount']    = pd.to_numeric(df['Billing Amount'],     errors='coerce')
    df['Age']               = pd.to_numeric(df['Age'],                errors='coerce')
    df.dropna(subset=['Billing Amount','Age','Date of Admission','Discharge Date'], inplace=True)
    df['Length of Stay'] = (df['Discharge Date'] - df['Date of Admission']).dt.days
    df['Age Group'] = pd.cut(df['Age'], bins=[0,18,35,50,65,120], labels=['<18','18-35','36-50','51-65','65+'])
    return df[df['Length of Stay'] >= 0].copy()

df_raw = load()

# ════════════════════════════ STATE ══════════════════════════════
if "af" not in st.session_state:
    st.session_state.af = {}
af = st.session_state.af

# ════════════════════════════ SIDEBAR ════════════════════════════
with st.sidebar:
    st.markdown("## 🎛️ Base Slicer")
    go_ = sorted(df_raw['Gender'].dropna().unique())
    co_ = sorted(df_raw['Medical Condition'].dropna().unique())
    sg  = st.multiselect("👤 Gender", go_, default=go_)
    sc  = st.multiselect("🩺 Medical Condition", co_, default=co_)
    
    d1, d2 = st.columns(2)
    mn, mx = df_raw['Date of Admission'].min().date(), df_raw['Date of Admission'].max().date()
    sd_ = d1.date_input("From", mn, min_value=mn, max_value=mx)
    ed_ = d2.date_input("To",   mx, min_value=mn, max_value=mx)

    mask = (df_raw['Gender'].isin(sg)) & (df_raw['Medical Condition'].isin(sc)) & \
           (df_raw['Date of Admission'].dt.date >= sd_) & (df_raw['Date of Admission'].dt.date <= ed_)
    df = df_raw[mask].copy()
    
    st.markdown("---")
    if st.button("🔄 Clear All Selections", use_container_width=True):
        st.session_state.af = {}
        st.rerun()

# ════════════════════════════ APPLY FILTERS ══════════════════════
dv = df.copy() 
for fld, val in af.items():
    if fld in dv.columns:
        dv = dv[dv[fld].astype(str) == val]

# ════════════════════════════ HELPERS ════════════════════════════
PAL = ["#818cf8","#a78bfa","#c084fc","#f472b6","#22d3ee","#4ade80","#facc15","#f97316"]

def rgba(h, a):
    r,g,b = int(h[1:3],16),int(h[3:5],16),int(h[5:7],16)
    return f"rgba({r},{g},{b},{a})"

def base(title, h=320):
    return dict(
        title=dict(text=title, font=dict(size=14,color="#e2e8f0",family="Inter"), x=0.02, y=0.95),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(10,10,26,.5)",
        font=dict(family="Inter",color="#64748b",size=10),
        xaxis=dict(gridcolor="rgba(99,102,241,.05)",showline=False,zeroline=False,tickfont=dict(size=9)),
        yaxis=dict(gridcolor="rgba(99,102,241,.05)",showline=False,zeroline=False,tickfont=dict(size=9)),
        height=h, margin=dict(l=20,r=20,t=40,b=20),
        hoverlabel=dict(bgcolor="#14142e",bordercolor="#818cf8",font_size=12)
    )

def make_pbi_bar(df_b, df_f, field, metric_col, title, axis='x', max_items=None, custom_order=None):
    """
    Creates a proper Power BI dual-trace cross-highlighted bar chart.
    If filtered by THIS field -> highlights the selection.
    If filtered by OTHER field -> overlays bright filtered data on dimmed base data.
    """
    def get_agg(d):
        if metric_col == 'count':
            v = d[field].value_counts().reset_index()
            v.columns = [field, 'val']
            return v
        else:
            v = d.groupby(field)[metric_col].sum().reset_index()
            v.columns = [field, 'val']
            return v
            
    b_agg = get_agg(df_b)
    if max_items: b_agg = b_agg.nlargest(max_items, 'val')
        
    if custom_order:
        b_agg[field] = pd.Categorical(b_agg[field].astype(str), categories=custom_order, ordered=True)
        b_agg.sort_values(field, inplace=True)
    elif axis == 'y':
        b_agg.sort_values('val', inplace=True, ascending=True)
    else:
        b_agg.sort_values('val', inplace=True, ascending=False)
        
    cats = b_agg[field].tolist()
    b_vals = b_agg['val'].tolist()
    
    f_agg = get_agg(df_f)
    f_agg = f_agg.set_index(field).reindex(cats).fillna(0).reset_index()
    f_vals = f_agg['val'].tolist()
    
    fig = go.Figure()
    is_curr = (metric_col != 'count')
    fmt = '$%{'+('y' if axis=='x' else 'x')+':,.0f}' if is_curr else '%{'+('y' if axis=='x' else 'x')+',} pts'
    t_fmt = '${:,.0f}' if is_curr else '{:,}'
    b_texts = [t_fmt.format(v) for v in b_vals]
    f_texts = [t_fmt.format(v) for v in f_vals]
    
    if len(af) == 0:
        clrs = [rgba(PAL[i%len(PAL)], 0.85) for i in range(len(cats))]
        fig.add_trace(go.Bar(
            x=cats if axis=='x' else b_vals, y=b_vals if axis=='x' else cats,
            orientation='v' if axis=='x' else 'h', marker=dict(color=clrs),
            hovertemplate='<b>%{'+('x' if axis=='x' else 'y')+'}</b><br>'+fmt+'<extra></extra>',
            text=b_texts, textposition='outside', textfont=dict(color='#a5b4fc',size=10)))
    elif field in af:
        sel = str(af[field])
        clrs = [rgba(PAL[i%len(PAL)], 0.9 if str(c) == sel else 0.15) for i, c in enumerate(cats)]
        fig.add_trace(go.Bar(
            x=cats if axis=='x' else b_vals, y=b_vals if axis=='x' else cats,
            orientation='v' if axis=='x' else 'h', marker=dict(color=clrs),
            hovertemplate='<b>%{'+('x' if axis=='x' else 'y')+'}</b><br>'+fmt+'<extra></extra>',
            text=b_texts, textposition='outside', textfont=dict(color='#a5b4fc',size=10)))
    else:
        # Base background
        fig.add_trace(go.Bar(
            x=cats if axis=='x' else b_vals, y=b_vals if axis=='x' else cats,
            orientation='v' if axis=='x' else 'h', marker=dict(color='rgba(99,102,241,0.15)'),
            hoverinfo='skip'))
        # Overlaid filtered bright bars
        clrs = [rgba(PAL[i%len(PAL)], 0.9) for i in range(len(cats))]
        fig.add_trace(go.Bar(
            x=cats if axis=='x' else f_vals, y=f_vals if axis=='x' else cats,
            orientation='v' if axis=='x' else 'h', marker=dict(color=clrs),
            hovertemplate='<b>%{'+('x' if axis=='x' else 'y')+'}</b><br>'+fmt+' (filtered)<extra></extra>',
            text=f_texts, textposition='outside', textfont=dict(color='#a5b4fc',size=10)))
        fig.update_layout(barmode='overlay')
        
    fig.update_layout(**base(title))
    return fig

def render(fig, key, field=None, axis="x"):
    """Robust cross-filter capturing click events safely via dict injection."""
    if field:
        ev = st.plotly_chart(fig, use_container_width=True, key=key, on_select="rerun", selection_mode="points")
        if ev and ev.selection and ev.selection.points:
            pt = ev.selection.points[0]
            val = None
            
            # Extract point properties securely
            pt_dict = dict(pt) if hasattr(pt, "keys") else (pt.__dict__ if hasattr(pt, "__dict__") else pt)
            if not isinstance(pt_dict, dict):
                try: pt_dict = dict(pt)
                except: pass

            if isinstance(pt_dict, dict):
                if axis in pt_dict: val = pt_dict[axis]
                elif "x" in pt_dict: val = pt_dict["x"]
                elif "y" in pt_dict: val = pt_dict["y"]

            if val is not None:
                val = str(val)
                if af.get(field) == val:
                    del st.session_state.af[field]
                else:
                    st.session_state.af[field] = val
                st.rerun()
                
        st.markdown('<p class="hint">💡 Click any bar to cross-filter · Click again to deselect</p>', unsafe_allow_html=True)
    else:
        st.plotly_chart(fig, use_container_width=True, key=key)

# ════════════════════════════ HERO & CHIPS ═══════════════════════
st.markdown("""<div class="hero">
  <h1 style="font-size: clamp(20px, 3.5vw, 36px);">Optimizing Hospital Operations and Revenue Using Interactive Healthcare Analytics Dashboard</h1>
  <p>Seamlessly Cross-Filtered • 5 Key Metrics • 5 Essential Graphs</p>
</div>""", unsafe_allow_html=True)

if af:
    chips = "".join(f'<span class="chip"><em>{f}:</em> {v}</span>' for f,v in af.items())
    st.markdown(f'<div class="chip-bar">🔍 {chips}</div>', unsafe_allow_html=True)

# ════════════════════════════ KPIs (dv) ══════════════════════════
if not len(dv):
    st.warning("⚠️ No data available for this selection.")
    st.stop()

st.markdown(f"""
<div class="kpi-row">
  <div class="kpi" style="--kg:linear-gradient(135deg,#818cf8,#a78bfa)">
    <div class="kpi-lbl">Total Patients</div>
    <div class="kpi-val">{len(dv):,}</div></div>
  <div class="kpi" style="--kg:linear-gradient(135deg,#c084fc,#e879f9)">
    <div class="kpi-lbl">Total Revenue</div>
    <div class="kpi-val">${dv['Billing Amount'].sum()/1e6:.1f}M</div></div>
  <div class="kpi" style="--kg:linear-gradient(135deg,#4ade80,#22d3ee)">
    <div class="kpi-lbl">Avg Billing</div>
    <div class="kpi-val">${dv['Billing Amount'].mean():,.0f}</div></div>
  <div class="kpi" style="--kg:linear-gradient(135deg,#facc15,#f97316)">
    <div class="kpi-lbl">Average Age</div>
    <div class="kpi-val">{dv['Age'].mean():.1f} yrs</div></div>
  <div class="kpi" style="--kg:linear-gradient(135deg,#22d3ee,#38bdf8)">
    <div class="kpi-lbl">Avg Stay Length</div>
    <div class="kpi-val">{dv['Length of Stay'].mean():.1f} d</div></div>
</div>""", unsafe_allow_html=True)

# ════════════════════════════ THE 5 CONNECTED GRAPHS ═════════════
st.markdown('<div class="sh">📊 Core Analytics</div>', unsafe_allow_html=True)
R1, R2 = st.columns([1, 1])

with R1:
    f1 = make_pbi_bar(df, dv, 'Medical Condition', 'count', "🩺 Medical Condition Breakdown", axis='x')
    render(f1, "g_cond", "Medical Condition", "x")
with R2:
    f2 = make_pbi_bar(df, dv, 'Age Group', 'count', "🎂 Patient Demographics (Age)", axis='x', custom_order=['<18','18-35','36-50','51-65','65+'])
    render(f2, "g_age", "Age Group", "x")

st.markdown('<div class="sh">🏥 Financial & Facility Operations</div>', unsafe_allow_html=True)
R3, R4 = st.columns([1, 1.3])

with R3:
    f3 = make_pbi_bar(df, dv, 'Insurance Provider', 'Billing Amount', "💳 Revenue by Insurance Provider", axis='y')
    render(f3, "g_ins", "Insurance Provider", "y")
    
with R4:
    # Revenue Trend (Time series, purely dependent on dv)
    tr = dv.groupby(dv['Date of Admission'].dt.to_period('M'))['Billing Amount'].sum().reset_index()
    tr.columns=['Date','Revenue']; tr['Date'] = tr['Date'].astype(str)
    
    f4 = go.Figure(go.Scatter(x=tr['Date'], y=tr['Revenue'], mode='lines+markers',
        line=dict(color='#818cf8',width=3,shape='spline'), marker=dict(size=6,color='#a78bfa'),
        fill='tozeroy', fillcolor='rgba(129,140,248,.1)',
        hovertemplate='<b>%{x}</b><br>Revenue: $%{y:,.0f}<extra></extra>'))
    f4.update_layout(**base("📈 Monthly Revenue Trend (Dynamic)"))
    render(f4, "g_trend")

# Graph 5: Wide Hospital Bar
f5 = make_pbi_bar(df, dv, 'Hospital', 'Billing Amount', "🏥 Top 15 Facilities by Revenue", axis='y', max_items=15)
f5.update_layout(height=400) # Slightly taller since it's wide
render(f5, "g_hosp", "Hospital", "y")