# ============================================================================
#  GRIDPILOT · Autonomous Commercial Energy Optimization — single-file build
#  Digital twin: 3 facilities · 148 simulated smart meters · 4 agents
#  Opens live at Day 7, 10:00 with realized history. No API keys required.
# ============================================================================
import copy
import inspect
import json
import math
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="GridPilot · Autonomous Energy Ops", page_icon="⚡",
                   layout="wide", initial_sidebar_state="expanded")

# ---- version-safe widget width + fragment probes ---------------------------
BW = {"width": "stretch"} if "width" in inspect.signature(st.button).parameters else {"use_container_width": True}
DW = {"width": "stretch"} if "width" in inspect.signature(st.download_button).parameters else {"use_container_width": True}
FW = {"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters else {"use_container_width": True}
if hasattr(st, "fragment"):
    try:
        _frag = st.fragment(run_every=2.0)
    except TypeError:
        _frag = st.fragment()
else:
    def _frag(f):
        return f

def frag_rerun():
    try:
        st.rerun(scope="fragment")
    except TypeError:
        st.rerun()

# ---- palette ----------------------------------------------------------------
P = dict(bg="#060B18", surf="#0C1426", surf2="#101B33", ink="#E8EDF7", mut="#8B96AD",
         cyan="#22D3EE", teal="#2DD4BF", lime="#A3E635", amber="#FBBF24", rose="#FB7185",
         red="#F43F5E", violet="#A78BFA", blue="#60A5FA", slate="#64748B")
AGENT_C = {"SENSE": P["violet"], "PRICE": P["amber"], "PLAN": P["cyan"], "ACT": P["lime"], "SYS": P["slate"]}
CHIP_C = {"EXEC": P["lime"], "AUTO": P["teal"], "PENDING": P["amber"], "APPROVED": P["cyan"],
          "REJECTED": P["rose"], "ENFORCED": P["amber"], "ALERT": P["red"], "INFO": P["slate"]}
STATUS_CHIP = {"Monitoring": "INFO", "Dispatching": "EXEC", "Autonomous": "AUTO",
               "Awaiting human": "PENDING", "Enforcing limits": "ENFORCED", "Responding": "ALERT"}

def rgba(h, a):
    """Plotly-safe alpha color: '#22D3EE' -> 'rgba(34,211,238,a)'."""
    h = h.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{a})"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"] { font-family:'Inter',sans-serif; }
.stApp{ background:
 radial-gradient(1100px 700px at 85% -10%, rgba(34,211,238,.09), transparent 60%),
 radial-gradient(900px 650px at -10% 110%, rgba(167,139,250,.08), transparent 55%),
 radial-gradient(700px 500px at 50% 120%, rgba(163,230,53,.05), transparent 60%), #060B18; color:#E8EDF7;}
header[data-testid="stHeader"]{ background:transparent; }
[data-testid="stToolbar"], [data-testid="stStatusWidget"], #MainMenu, footer{ display:none !important; visibility:hidden; }
[data-testid="stAppViewBlockContainer"]{ padding-top:1.1rem; padding-bottom:2rem; max-width:1480px; }
[data-testid="stSidebar"] > div:first-child{ background:linear-gradient(180deg,#0A1222 0%,#0B1530 100%); border-right:1px solid rgba(34,211,238,.16); }
[data-testid="stSidebar"] * { color:#C7D2E8; }
h1,h2,h3{ font-family:'Space Grotesk',sans-serif; color:#E8EDF7; }
[data-testid="stWidgetLabel"] p{ color:#B9C4DA !important; font-weight:600; font-size:.82rem; letter-spacing:.02em; }
[data-testid="stCaptionContainer"] p, .stCaption{ color:#8B96AD !important; }
::-webkit-scrollbar{ width:10px; height:10px; }
::-webkit-scrollbar-track{ background:#0A1222; border-radius:8px; }
::-webkit-scrollbar-thumb{ background:linear-gradient(180deg,#22D3EE,#A78BFA); border-radius:8px; border:2px solid #0A1222; }
::-webkit-scrollbar-thumb:hover{ background:linear-gradient(180deg,#67E8F9,#C4B5FD); }
* { scrollbar-width:thin; scrollbar-color:#22D3EE #0A1222; }
.stButton>button, .stDownloadButton>button{ background:linear-gradient(180deg,#152238,#0E1930); border:1px solid rgba(34,211,238,.35);
 color:#DCE7FA; border-radius:10px; font-weight:600; font-family:'Space Grotesk',sans-serif; transition:all .18s ease; }
.stButton>button:hover, .stDownloadButton>button:hover{ border-color:#22D3EE; box-shadow:0 0 16px rgba(34,211,238,.35); transform:translateY(-1px); color:#fff; }
[data-testid="stBaseButton-primary"]{ background:linear-gradient(90deg,#22D3EE,#60A5FA) !important; color:#04121A !important; border:none !important; font-weight:700; }
[data-testid="stBaseButton-primary"]:hover{ box-shadow:0 0 20px rgba(34,211,238,.55) !important; }
[data-baseweb="select"] > div{ background:#0E1930 !important; border-color:rgba(139,150,173,.3) !important; color:#E8EDF7 !important; border-radius:10px !important; }
[data-baseweb="select"] svg{ fill:#8B96AD !important; }
ul[role="listbox"]{ background:#0E1930 !important; border:1px solid rgba(34,211,238,.25) !important; }
li[role="option"]{ color:#C7D2E8 !important; }
li[role="option"]:hover{ background:rgba(34,211,238,.12) !important; }
li[aria-selected="true"]{ background:rgba(34,211,238,.18) !important; }
[data-testid="stSlider"] [role="slider"], [data-testid="stSelectSlider"] [role="slider"]{ background:#22D3EE !important; border:none !important; box-shadow:0 0 10px rgba(34,211,238,.8) !important; }
[data-testid="stSlider"] [data-baseweb="slider"] > div{ background:rgba(139,150,173,.22) !important; }
[data-testid="stSlider"] [data-baseweb="slider"] > div > div{ background:linear-gradient(90deg,#22D3EE,#A78BFA) !important; }
[data-testid="stToggle"] [role="switch"]{ background:#24324F !important; }
[data-testid="stToggle"] [role="switch"][aria-checked="true"]{ background:#22D3EE !important; }
[data-testid="stRadio"] [role="radiogroup"]{ gap:8px; flex-wrap:wrap; }
[data-testid="stRadio"] label{ background:#0E1930; border:1px solid rgba(139,150,173,.28); border-radius:999px; padding:5px 14px; margin:0; transition:all .15s ease; }
[data-testid="stRadio"] label > div:first-child{ display:none; }
[data-testid="stRadio"] label p{ font-family:'Space Grotesk',sans-serif; font-weight:600; font-size:.85rem; color:#B9C4DA; }
[data-testid="stRadio"] label:has(input:checked){ background:linear-gradient(90deg,rgba(34,211,238,.22),rgba(167,139,250,.22)); border-color:#22D3EE; box-shadow:0 0 12px rgba(34,211,238,.25); }
[data-testid="stRadio"] label:has(input:checked) p{ color:#FFFFFF; }
[data-testid="stExpander"] details{ background:#0C1426; border:1px solid rgba(139,150,173,.22); border-radius:12px; }
[data-testid="stExpander"] summary p{ color:#C7D2E8 !important; font-weight:600; }
[data-testid="stAppViewContainer"] [data-testid="stHorizontalBlock"]{ flex-wrap:wrap; }
[data-testid="stAppViewContainer"] [data-testid="column"]{ flex:1 1 300px; min-width:280px; }
hr{ border-color:rgba(139,150,173,.2); }
.mast{ display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; padding:6px 2px 12px; border-bottom:1px solid rgba(34,211,238,.18); margin-bottom:12px; animation:fadeUp .5s ease; }
.brand{ display:flex; align-items:center; gap:12px; }
.wordmark{ font-family:'Space Grotesk',sans-serif; font-size:1.7rem; font-weight:700; letter-spacing:.04em; line-height:1; }
.wordmark span{ background:linear-gradient(90deg,#22D3EE,#A78BFA); -webkit-background-clip:text; background-clip:text; color:transparent; }
.tag{ font-size:.72rem; color:#8B96AD; letter-spacing:.18em; text-transform:uppercase; margin-top:3px; }
.mpills{ display:flex; gap:8px; flex-wrap:wrap; }
.mpill{ font-family:'JetBrains Mono',monospace; font-size:.7rem; color:#B9C4DA; background:#0E1930; border:1px solid rgba(139,150,173,.25); border-radius:999px; padding:4px 12px; }
.mpill.hot{ color:#67E8F9; border-color:rgba(34,211,238,.5); }
.strip{ display:flex; align-items:center; gap:14px; flex-wrap:wrap; background:linear-gradient(90deg,#101B33,#0C1426); border:1px solid rgba(34,211,238,.2); border-radius:14px; padding:10px 16px; margin:8px 0 10px; }
.clock{ font-family:'JetBrains Mono',monospace; font-size:1.5rem; font-weight:700; color:#E8EDF7; letter-spacing:.03em; }
.dot{ display:inline-block; width:9px; height:9px; border-radius:50%; background:#A3E635; box-shadow:0 0 10px #A3E635; animation:blink 1.3s infinite; margin-right:5px; }
.dot.off{ background:#FBBF24; box-shadow:0 0 8px #FBBF24; animation:none; }
.spill{ font-family:'JetBrains Mono',monospace; font-size:.74rem; font-weight:600; border-radius:999px; padding:4px 12px; border:1px solid; }
.banner{ border-radius:12px; padding:10px 16px; margin:6px 0; font-family:'Space Grotesk',sans-serif; font-weight:600; font-size:.9rem; animation:pulse 2.2s infinite; }
.banner.cpp{ background:linear-gradient(90deg,rgba(244,63,94,.28),rgba(251,113,133,.12)); border:1px solid rgba(244,63,94,.6); color:#FECDD3; }
.banner.dr{ background:linear-gradient(90deg,rgba(251,191,36,.25),rgba(251,191,36,.08)); border:1px solid rgba(251,191,36,.55); color:#FDE68A; }
.banner.next{ background:rgba(96,165,250,.1); border:1px solid rgba(96,165,250,.35); color:#BFDBFE; animation:none; font-weight:500; font-size:.8rem; }
.kgrid{ display:grid; grid-template-columns:repeat(6,1fr); gap:10px; margin:10px 0; }
.kcard{ background:linear-gradient(180deg,#101B33,#0C1426); border:1px solid rgba(139,150,173,.18); border-top:2px solid var(--acc); border-radius:12px; padding:10px 12px; }
.klabel{ font-size:.64rem; letter-spacing:.14em; text-transform:uppercase; color:#8B96AD; font-weight:600; }
.kval{ font-family:'JetBrains Mono',monospace; font-size:1.4rem; font-weight:700; color:#E8EDF7; margin:3px 0 1px; }
.ksub{ font-size:.7rem; color:var(--acc); font-family:'JetBrains Mono',monospace; }
.sec{ display:flex; align-items:baseline; justify-content:space-between; margin:16px 0 8px; }
.sectitle{ font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:1.02rem; color:#E8EDF7; border-left:3px solid #22D3EE; padding-left:10px; }
.secnote{ font-size:.72rem; color:#8B96AD; }
.mgrid{ display:grid; grid-template-columns:repeat(5,1fr); gap:10px; margin:8px 0; }
.meter{ background:#0C1426; border:1px solid rgba(139,150,173,.18); border-radius:12px; padding:9px 12px; }
.mtop{ display:flex; justify-content:space-between; font-size:.7rem; color:#8B96AD; font-weight:600; letter-spacing:.05em; }
.mtop b{ font-family:'JetBrains Mono',monospace; color:#E8EDF7; font-size:.78rem; }
.mbar{ height:7px; background:#1A2740; border-radius:6px; margin:7px 0 5px; overflow:hidden; }
.mfill{ height:100%; border-radius:6px; transition:width .6s ease; }
.msub{ font-size:.66rem; color:#8B96AD; font-family:'JetBrains Mono',monospace; }
.feed{ background:#0C1426; border:1px solid rgba(139,150,173,.18); border-radius:12px; padding:6px 10px; max-height:320px; overflow-y:auto; }
.frow{ display:flex; gap:8px; align-items:baseline; padding:7px 4px; border-bottom:1px solid rgba(139,150,173,.1); font-size:.76rem; }
.frow:last-child{ border-bottom:none; }
.ftime{ font-family:'JetBrains Mono',monospace; color:#8B96AD; font-size:.68rem; white-space:nowrap; }
.badge{ font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:.62rem; letter-spacing:.08em; border-radius:5px; padding:2px 7px; color:#04121A; white-space:nowrap; }
.fbody{ flex:1; color:#C7D2E8; }
.fbody b{ color:#E8EDF7; }
.fdetail{ color:#8B96AD; font-size:.7rem; }
.chip{ font-family:'JetBrains Mono',monospace; font-size:.62rem; font-weight:700; border-radius:5px; padding:2px 7px; border:1px solid; white-space:nowrap; }
.fimpact{ font-family:'JetBrains Mono',monospace; font-size:.7rem; color:#67E8F9; white-space:nowrap; }
.logwrap{ background:#0C1426; border:1px solid rgba(139,150,173,.18); border-radius:12px; padding:4px 12px; max-height:430px; overflow-y:auto; }
.tbl{ width:100%; border-collapse:collapse; font-size:.78rem; }
.tbl th{ text-align:left; color:#8B96AD; font-size:.66rem; letter-spacing:.1em; text-transform:uppercase; padding:8px 10px; border-bottom:1px solid rgba(34,211,238,.25); }
.tbl td{ padding:8px 10px; border-bottom:1px solid rgba(139,150,173,.1); color:#C7D2E8; font-family:'JetBrains Mono',monospace; font-size:.74rem; }
.tbl td:first-child{ font-family:'Inter',sans-serif; color:#E8EDF7; }
.tbl tr:last-child td{ border-bottom:none; }
.tou{ display:flex; gap:3px; margin:8px 0; }
.tcell{ flex:1; border-radius:7px; padding:6px 2px; text-align:center; font-family:'JetBrains Mono',monospace; position:relative; border:1px solid transparent; }
.tcell .th{ font-size:.6rem; color:rgba(232,237,247,.75); }
.tcell .tp{ font-size:.62rem; font-weight:700; color:#E8EDF7; }
.tcell.tcur{ outline:2px solid #22D3EE; box-shadow:0 0 12px rgba(34,211,238,.5); }
.tevent{ position:absolute; top:2px; right:3px; width:6px; height:6px; border-radius:50%; background:#F43F5E; box-shadow:0 0 6px #F43F5E; }
.acards{ display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin:8px 0; }
.acard{ background:linear-gradient(180deg,#101B33,#0C1426); border:1px solid rgba(139,150,173,.18); border-top:2px solid var(--acc); border-radius:12px; padding:12px; }
.aicon{ font-size:1.3rem; }
.aname{ font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:.95rem; color:#E8EDF7; }
.arole{ font-size:.68rem; color:#8B96AD; margin:2px 0 8px; }
.ameta{ font-family:'JetBrains Mono',monospace; font-size:.66rem; color:#B9C4DA; margin-top:8px; line-height:1.7; }
.apcard{ background:linear-gradient(90deg,rgba(251,191,36,.1),rgba(12,20,38,.6)); border:1px solid rgba(251,191,36,.45); border-radius:12px; padding:12px 14px; margin:8px 0 4px; }
.aptitle{ font-family:'Space Grotesk',sans-serif; font-weight:700; color:#FDE68A; font-size:.9rem; }
.apdetail{ font-size:.76rem; color:#C7D2E8; margin:5px 0; }
.apmeta{ display:flex; gap:8px; flex-wrap:wrap; }
.guard{ display:flex; gap:8px; flex-wrap:wrap; margin:6px 0 10px; }
.gchip{ font-family:'JetBrains Mono',monospace; font-size:.68rem; color:#A7F3D0; background:rgba(45,212,191,.08); border:1px solid rgba(45,212,191,.35); border-radius:999px; padding:4px 12px; }
.conn{ background:linear-gradient(180deg,#101B33,#0C1426); border:1px solid rgba(139,150,173,.2); border-radius:12px; padding:12px 14px; margin-bottom:6px; }
.cname{ font-family:'Space Grotesk',sans-serif; font-weight:700; color:#E8EDF7; font-size:.9rem; }
.cproto{ font-size:.66rem; color:#67E8F9; font-family:'JetBrains Mono',monospace; margin:3px 0; }
.cend{ font-size:.64rem; color:#8B96AD; font-family:'JetBrains Mono',monospace; }
.codebox{ background:#0A1322; border:1px solid rgba(34,211,238,.25); border-radius:12px; padding:12px 14px; font-family:'JetBrains Mono',monospace; font-size:.68rem; color:#A5F3FC; overflow-x:auto; white-space:pre; max-height:300px; overflow-y:auto; }
.facts{ display:flex; gap:8px; flex-wrap:wrap; margin:8px 0; }
.fact{ font-family:'JetBrains Mono',monospace; font-size:.7rem; color:#B9C4DA; background:#0E1930; border:1px solid rgba(139,150,173,.25); border-radius:8px; padding:5px 12px; }
.fact b{ color:#67E8F9; }
.foot{ margin-top:26px; padding-top:12px; border-top:1px solid rgba(139,150,173,.15); font-size:.68rem; color:#64748B; font-family:'JetBrains Mono',monospace; display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; }
.hint{ font-size:.72rem; color:#8B96AD; background:rgba(96,165,250,.07); border:1px solid rgba(96,165,250,.25); border-radius:10px; padding:7px 12px; margin:6px 0; }
@keyframes blink{ 0%,100%{opacity:1} 50%{opacity:.35} }
@keyframes pulse{ 0%,100%{box-shadow:0 0 0 rgba(244,63,94,0)} 50%{box-shadow:0 0 22px rgba(244,63,94,.25)} }
@keyframes fadeUp{ from{opacity:0; transform:translateY(8px)} to{opacity:1; transform:none} }
@media(max-width:1150px){ .kgrid{grid-template-columns:repeat(3,1fr)} .mgrid{grid-template-columns:repeat(3,1fr)} .acards{grid-template-columns:repeat(2,1fr)} }
@media(max-width:640px){ .kgrid{grid-template-columns:repeat(2,1fr)} .mgrid{grid-template-columns:repeat(2,1fr)} .acards{grid-template-columns:1fr} .clock{font-size:1.15rem} .tou{flex-wrap:wrap} .tcell{flex:1 1 14%} }
"""

# ---- constants ---------------------------------------------------------------
N, DT = 96, 0.25
HOURS = np.arange(N) / 4.0
DEMAND_RATE, DR_INCENTIVE, EFF = 18.0, 0.50, 0.92

def tou(h):
    if h < 7 or h >= 22: return 0.085, "OFF-PEAK"
    if h < 16: return 0.16, "MID-PEAK"
    return 0.28, "ON-PEAK"

TOU_ARR = np.array([tou(h)[0] for h in HOURS])
TIERS = [tou(h)[1] for h in HOURS]
TIER_C = {"OFF-PEAK": P["blue"], "MID-PEAK": P["teal"], "ON-PEAK": P["amber"]}
CO2 = np.array([0.40 - 0.17 * math.exp(-((h - 12.5) ** 2) / 14) + 0.09 * math.exp(-((h - 19) ** 2) / 6) for h in HOURS])

SCENARIOS = {
    "heatwave": dict(label="🔥 Heatwave · Price spike", temp=38, hvac=1.45, bias=0.03, wx="🔥 38°C",
                     occ={"meridian": 1.0, "harbor": 1.06, "northgate": 1.0},
                     events=[dict(kind="cpp", t0=9.5, t1=11.0, mult=2.2, src="market"),
                             dict(kind="cpp", t0=16.0, t1=19.0, mult=None, src="forecast")],
                     desc="38°C heatwave. Market spikes overlay TOU; HVAC stress +45%. Evening CPP forecast."),
    "weekday": dict(label="🏙️ Weekday · Normal grid", temp=24, hvac=1.0, bias=0.0, wx="⛅ 24°C",
                    occ={"meridian": 1.0, "harbor": 1.0, "northgate": 1.0}, events=[],
                    desc="Typical weekday. Savings come from TOU arbitrage, pre-cooling and EV shifting."),
    "dr": dict(label="🛑 Grid emergency · Demand response", temp=31, hvac=1.18, bias=0.015, wx="🌤️ 31°C",
               occ={"meridian": 1.0, "harbor": 1.0, "northgate": 1.0},
               events=[dict(kind="dr", t0=15.0, t1=18.0, capf=0.78, src="utility")],
               desc="Utility OpenADR event 15:00–18:00. Cap tightens to 78%; $0.50/kWh curtailment incentive."),
    "weekend": dict(label="🛍️ Weekend · Low occupancy", temp=26, hvac=0.8, bias=-0.01, wx="⛅ 26°C",
                    occ={"meridian": 0.25, "harbor": 1.15, "northgate": 0.7}, events=[],
                    desc="Office dark, mall busy. Agents re-weight flexibility toward retail loads."),
    "coldsnap": dict(label="❄️ Cold snap · Morning ramp", temp=-6, hvac=1.35, bias=0.02, wx="❄️ −6°C", heating=True,
                     occ={"meridian": 0.92, "harbor": 0.95, "northgate": 1.0},
                     events=[dict(kind="cpp", t0=7.0, t1=9.0, mult=2.6, src="market")],
                     desc="−6°C. Electric heating ramps at dawn; morning price spike 07:00–09:00."),
}

BUILDINGS = [
    dict(id="meridian", name="Meridian Tower", icon="🏢", kind="Class-A Office", area="42,000 m²", floors=28, meters=64,
         base=110, occ_kw=330, hvac_max=430, hvac_flex=0.85, refrig=0, refrig_flex=0.0,
         ev_kw=60, ev_t0=8, ev_t1=18, ev_deadline=19, ev_flat=False,
         batt_kwh=260, batt_kw=130, setpoint=21.5, band=(19.5, 24.5),
         occ_h=[0, 6, 7, 8, 9, 12, 13, 17, 18, 20, 24], occ_v=[.02, .02, .15, .55, .90, .95, .85, .90, .45, .08, .02],
         assets=[("Rooftop chiller plant", 190, "hvac"), ("VAV air handlers · zones 1–28", 150, "hvac"),
                 ("LED lighting · 28 floors", 120, "occ"), ("Plug loads & IT rooms", 150, "occ"),
                 ("Elevator bank A/B", 45, "base"), ("EV garage · 24 stalls", 60, "ev")]),
    dict(id="harbor", name="Harbor Point Mall", icon="🛍️", kind="Retail & Food Hall", area="68,000 m²", floors=4, meters=52,
         base=70, occ_kw=300, hvac_max=215, hvac_flex=0.70, refrig=48, refrig_flex=0.5,
         ev_kw=130, ev_t0=10, ev_t1=20, ev_deadline=22, ev_flat=False,
         batt_kwh=160, batt_kw=80, setpoint=22.0, band=(20.0, 25.0),
         occ_h=[0, 9, 10, 12, 15, 19, 21, 22, 24], occ_v=[.03, .05, .45, .80, .75, .95, .70, .15, .03],
         assets=[("RTUs · concourse & anchors", 120, "hvac"), ("Chilled-water loop", 95, "hvac"),
                 ("Food-hall refrigeration", 48, "refrig"), ("Lighting & signage", 170, "occ"),
                 ("Escalators & vertical", 60, "base"), ("EV plaza · 40 stalls", 130, "ev")]),
    dict(id="northgate", name="Northgate Cold Hub", icon="❄️", kind="Cold-Chain Logistics", area="31,000 m²", floors=2, meters=32,
         base=55, occ_kw=95, hvac_max=45, hvac_flex=0.40, refrig=255, refrig_flex=0.6,
         ev_kw=230, ev_t0=15, ev_t1=20, ev_deadline=23, ev_flat=True,
         batt_kwh=420, batt_kw=210, setpoint=18.0, band=(16.0, 22.0),
         occ_h=[0, 5, 6, 8, 12, 14, 16, 18, 22, 24], occ_v=[.35, .40, .80, .90, .70, .95, .85, .50, .35, .35],
         assets=[("Compressor rack A · frozen", 140, "refrig"), ("Compressor rack B · chilled", 115, "refrig"),
                 ("Dock heating & HVAC", 45, "hvac"), ("Sorting line & conveyors", 70, "occ"),
                 ("LED high-bay lighting", 25, "occ"), ("Fleet chargers · 18 vans", 230, "ev")]),
]
BMAP = {b["id"]: b for b in BUILDINGS}

CONN = [
    dict(id="meter", name="Smart Meter Gateway", proto="MQTT · Sparkplug B / ANSI C12.19", end="mqtts://sandbox.gridpilot.io:8883", note="148 revenue-grade meters · 15-min intervals"),
    dict(id="adr", name="Utility OpenADR 2.0b", proto="VEN · event poll 30 s", end="https://adr.utility-sandbox.example/OpenADR2/Simple", note="Demand-response events & CPP notices"),
    dict(id="bms", name="BMS Bridge", proto="BACnet/IP · Modbus TCP", end="bacnet://10.20.0.4:47808", note="412 points · setpoints, valves, VFDs"),
    dict(id="wx", name="Weather Feed", proto="NOAA + ECMWF blend", end="https://wx.gridpilot.io/v2/blend", note="Hourly temp / irradiance · forecast horizon 48 h"),
    dict(id="hist", name="Historian Sink", proto="TimescaleDB · TLS", end="postgres://historian:5432/gridpilot", note="Immutable telemetry & decision archive"),
    dict(id="hook", name="REST / Webhooks", proto="HTTPS · HMAC-signed", end="https://hooks.gridpilot.io/dispatch", note="Outbound dispatch & approval events"),
]

# ---- tiny helpers -------------------------------------------------------------
def md(x): st.markdown(x, unsafe_allow_html=True)
def fmt_t(i): i = int(i); return f"{i // 4:02d}:{(i % 4) * 15:02d}"
def money(x): return f"${x:,.0f}"
def i_now(s): return min(s["idx"], N - 1)
def badge(a): return f'<span class="badge" style="background:{AGENT_C.get(a, P["slate"])}">{a}</span>'

def chip(stt, label=None):
    c = CHIP_C.get(stt, P["slate"])
    return (f'<span class="chip" style="color:{c};border-color:{rgba(c, 0.35)};background:{rgba(c, 0.08)}">'
            f'{label or stt}</span>')

def cold_temp(s):
    i = i_now(s)
    rb = s["plan"]["comps"]["northgate"]["refrig"][i]
    curtail = float(np.clip(1 - s["opt"]["comps"]["northgate"]["refrig"][i] / max(rb, 1e-6), 0, 1))
    return min(-15.2, -18 + 3.0 * curtail + 0.12 * math.sin(i * 1.3))

# ---- profile / plan builders ---------------------------------------------------
def occ_curve(b, scale): return np.interp(HOURS, b["occ_h"], b["occ_v"]) * scale

def build_components(sc):
    comps = {}
    for b in BUILDINGS:
        occ = occ_curve(b, sc["occ"][b["id"]])
        base = np.full(N, b["base"]) * (1 + 0.03 * np.sin(HOURS * 1.7))
        occload = b["occ_kw"] * occ
        if sc.get("heating"):
            diurnal = 0.55 + 0.5 * np.exp(-((HOURS - 7.5) ** 2) / 6) + 0.45 * np.exp(-((HOURS - 19) ** 2) / 8)
        else:
            diurnal = 0.35 + 0.75 * np.exp(-((HOURS - 15) ** 2) / 26)
        hvac = np.minimum(b["hvac_max"] * sc["hvac"] * (0.30 + 0.70 * occ) * diurnal, b["hvac_max"] * 1.32)
        refrig = (np.full(N, b["refrig"]) * (1 + 0.05 * np.sin(HOURS * 2.3 + 1)) * (1 + 0.12 * (sc["hvac"] - 1))
                  if b["refrig"] else np.zeros(N))
        mask = (HOURS >= b["ev_t0"]) & (HOURS < b["ev_t1"])
        if b["ev_flat"]:
            ev = np.where(mask, b["ev_kw"], 0.0)
        else:
            shape = occ / max(occ[mask].max(), 1e-6) if mask.any() else occ
            ev = np.where(mask, b["ev_kw"] * shape, 0.0)
        comps[b["id"]] = dict(base=base, occ=occload, hvac=hvac, refrig=refrig, ev=ev)
    return comps

def build_prices(events, spike, rng):
    p = TOU_ARR.copy()
    for e in events:
        if e["kind"] == "cpp":
            m = e.get("mult") or spike
            p[int(e["t0"] * 4):int(e["t1"] * 4)] *= m
    return p * np.clip(1 + rng.normal(0, 0.02, N), 0.94, 1.06)

def build_cap(events, cap):
    c = np.full(N, float(cap))
    for e in events:
        if e["kind"] == "dr": c[int(e["t0"] * 4):int(e["t1"] * 4)] *= e["capf"]
    return c

def dr_mask_of(events):
    m = np.zeros(N, dtype=bool)
    for e in events:
        if e["kind"] == "dr": m[int(e["t0"] * 4):int(e["t1"] * 4)] = True
    return m

# ---- optimizer ------------------------------------------------------------------
def shift_windows(arr, prices, frac, ceiling, pre_h, start):
    out = arr.copy()
    if frac <= 0 or start >= N - 1: return out
    thr = max(np.quantile(prices[start:], 0.72), 0.20)
    hot = prices >= thr
    hot[:start] = False
    i = start
    while i < N:
        if not hot[i]:
            i += 1; continue
        j = i
        while j < N and hot[j]: j += 1
        p0, p1 = max(start, i - int(pre_h * 4)), i
        pre = np.array([k for k in range(p0, p1) if not hot[k]], dtype=int)
        if len(pre):
            move = out[i:j] * frac
            head = np.maximum(0.0, ceiling - out[pre])
            if head.sum() > 0:
                E = move.sum() * 1.04
                alloc = np.minimum(head / head.sum() * E, head)
                scale = (alloc.sum() / 1.04) / max(move.sum(), 1e-9)
                out[i:j] -= move * scale
                out[pre] += alloc
        i = j
    return out

def resched_ev(default, prices, b, start):
    out = default.copy()
    dl = int(b["ev_deadline"] * 4)
    if start >= dl: return out
    remain = float(default[start:dl].sum())
    out[start:] = 0.0
    left = remain
    for i in sorted(range(start, dl), key=lambda k: prices[k]):
        take = min(b["ev_kw"], left)
        out[i] = take; left -= take
        if left <= 1e-6: break
    if left > 1e-6 and remain > 0:  # safety: never miss charging energy
        out[start:dl] = np.maximum(out[start:dl], default[start:dl] * left / remain)
    return out

def battery_dispatch(prices, cap_kwh, pmax, soc0, start, force):
    kw, soc = np.zeros(N), np.full(N, 0.5)
    if cap_kwh < 1: return kw, soc
    s = soc0 * cap_kwh
    lo, hi = 0.10 * cap_kwh, 0.95 * cap_kwh
    dthr = max(0.22, float(np.quantile(prices, 0.80)))
    for i in range(start, N):
        p = 0.0
        if (prices[i] >= dthr or force[i]) and s > lo + 1e-6:
            p = -min(pmax, (s - lo) * EFF / DT)
        elif prices[i] <= 0.105 and s < hi - 1e-6:
            p = min(pmax, (hi - s) / DT / EFF)
        s += p * DT * EFF if p > 0 else p * DT / EFF
        s = float(np.clip(s, lo, hi))
        kw[i], soc[i] = p, s / cap_kwh
    return kw, soc

def optimize(plan, params, start=0, prev=None, locked=None, socs=None, overrides=None, boost=None):
    start = min(start, N - 1)
    prices, cap = plan["prices"], plan["cap"]
    flex = params["flex"] / 100.0
    bs = params["batt"] / 100.0
    overrides = overrides or {}
    boost = boost or []
    force = plan["dr_mask"].copy()
    for w in boost: force[int(w["x0"]):int(w["x1"])] = True
    co, bkw, bsoc, btot, setp = {}, {}, {}, np.zeros(N), {}
    for b in BUILDINGS:
        cb = plan["comps"][b["id"]]
        c = {k: v.copy() for k, v in cb.items()}
        c["hvac"] = shift_windows(c["hvac"], prices, flex * b["hvac_flex"], b["hvac_max"] * 1.32, 3.0, start)
        if b["refrig"] > 0:
            c["refrig"] = shift_windows(c["refrig"], prices, flex * b["refrig_flex"], b["refrig"] * 1.25, 1.5, start)
        c["ev"] = resched_ev(cb["ev"], prices, b, start)
        ov = overrides.get(b["id"], b["setpoint"])
        f = 1 + 0.05 * (b["setpoint"] - ov)
        c["hvac"][start:] = np.minimum(c["hvac"][start:] * f, b["hvac_max"] * 1.32)
        for w in boost:
            x0, x1 = max(int(w["x0"]), start), int(w["x1"])
            if x1 > x0:
                c["hvac"][x0:x1] = np.maximum(c["hvac"][x0:x1] * 0.88, cb["hvac"][x0:x1] * 0.60)
        capk, pk = b["batt_kwh"] * bs, b["batt_kw"] * bs
        s0 = (socs or {}).get(b["id"], 0.5)
        kw, soc = battery_dispatch(prices, capk, pk, s0, start, force)
        if prev is not None:
            kw[:start] = prev["batt_kw"][b["id"]][:start]
            soc[:start] = prev["batt_soc"][b["id"]][:start]
            for k in c: c[k][:start] = prev["comps"][b["id"]][k][:start]
        co[b["id"]], bkw[b["id"]], bsoc[b["id"]] = c, kw, soc
        btot += kw
        sp = np.full(N, ov)
        sp[c["hvac"] > cb["hvac"] * 1.06] = ov - 1.0
        sp[c["hvac"] < cb["hvac"] * 0.94] = ov + 0.7
        for w in boost: sp[int(w["x0"]):int(w["x1"])] = ov + 0.7
        setp[b["id"]] = np.clip(sp, b["band"][0], b["band"][1])
    b_total = {bid: sum(co[bid].values()) + bkw[bid] for bid in co}
    total = sum(b_total.values())
    notes = []
    for i in range(start, N):
        ex = total[i] - cap[i]
        if ex <= 0.5: continue
        shed = 0.0
        for b in BUILDINGS:
            h = co[b["id"]]["hvac"]
            take = min(max(0.0, h[i] - plan["comps"][b["id"]]["hvac"][i] * 0.55), ex - shed)
            h[i] -= take; shed += take
            if shed >= ex - 1e-6: break
        if shed < ex - 1e-6:
            for b in BUILDINGS:
                e = co[b["id"]]["ev"]
                take = min(e[i], ex - shed)
                if take > 0:
                    dl = int(b["ev_deadline"] * 4)
                    for j in sorted(range(i + 1, dl), key=lambda k: prices[k]):
                        if total[j] + take <= cap[j] and e[j] + take <= b["ev_kw"]:
                            e[i] -= take; e[j] += take; total[j] += take; shed += take; break
                if shed >= ex - 1e-6: break
        if shed < ex - 1e-6:
            for b in BUILDINGS:
                r = co[b["id"]]["refrig"]
                take = min(max(0.0, r[i] - plan["comps"][b["id"]]["refrig"][i] * 0.5), ex - shed)
                r[i] -= take; shed += take
                if shed >= ex - 1e-6: break
        if shed < ex - 1e-6:
            for b in BUILDINGS:
                h = co[b["id"]]["hvac"]
                take = min(h[i], ex - shed); h[i] -= take; shed += take
                if shed >= ex - 1e-6: break
            notes.append((i, ex))
        total[i] -= shed
    b_total = {bid: sum(co[bid].values()) + bkw[bid] for bid in co}
    total = sum(b_total.values())
    if locked is not None: total[:start] = locked[:start]
    return dict(total=total, comps=co, batt_kw=bkw, batt_soc=bsoc, batt_total=btot,
                b_total=b_total, setpoints=setp, notes=notes)

def projections(plan, opt):
    pr, base, o, cap, dr = plan["prices"], plan["base_total"], opt["total"], plan["cap"], plan["dr_mask"]
    def cost(a): return float((a * DT * pr).sum() + a.max() * DEMAND_RATE / 30)
    cb, co = cost(base), cost(o)
    credit = float(np.maximum(0, (base - o)[dr]).sum() * DT * DR_INCENTIVE)
    pen = float(np.maximum(0, (base - cap)[dr]).sum() * DT * DR_INCENTIVE)
    cb += pen; co -= credit
    per = {bid: dict(cb=cost(plan["b_total"][bid]), co=cost(opt["b_total"][bid]),
                     pb=float(plan["b_total"][bid].max()), po=float(opt["b_total"][bid].max())) for bid in plan["b_total"]}
    return dict(cb=cb, co=co, sav=cb - co, pct=100 * (cb - co) / max(cb, 1), credit=credit, pen=pen, per=per,
                co2=float((base * DT * CO2).sum() - (o * DT * CO2).sum()),
                pb=float(base.max()), po=float(o.max()))

def make_plan(s):
    sc = SCENARIOS[s["params"]["scen"]]
    rng = np.random.default_rng(1000 + s["day"])
    prices = build_prices(s["events"], s["params"]["spike"], rng)
    comps = build_components(sc)
    b_total = {bid: sum(c.values()) for bid, c in comps.items()}
    base_total = sum(b_total.values())
    fc = base_total * (1 + sc["bias"] + 0.04 * np.sin(HOURS * 0.9 + s["day"]) + rng.normal(0, 0.03, N))
    fc = pd.Series(fc).rolling(3, min_periods=1, center=True).mean().to_numpy()
    band = 0.055 + 0.03 * (sc["hvac"] - 1)
    return dict(prices=prices, cap=build_cap(s["events"], s["params"]["cap"]), dr_mask=dr_mask_of(s["events"]),
                comps=comps, b_total=b_total, base_total=base_total, forecast=fc,
                flo=fc * (1 - band), fhi=fc * (1 + band),
                occ={b["id"]: occ_curve(b, sc["occ"][b["id"]]) for b in BUILDINGS})

# ---- simulation state -------------------------------------------------------------
def add_log(s, agent, action, detail="", impact="", status="EXEC", bldg="Portfolio", t=None):
    tt = t or f"D{s['day']} {fmt_t(s['idx'])}"
    s["log"].insert(0, dict(t=tt, agent=agent, action=action, detail=detail, impact=impact, status=status, bldg=bldg))
    s["log"] = s["log"][:250]
    if agent in s["agents"]:
        s["agents"][agent]["tasks"] += 1
        s["agents"][agent]["last"] = tt
        s["agents"][agent]["status"] = {"EXEC": "Dispatching", "AUTO": "Autonomous", "PENDING": "Awaiting human",
                                        "ENFORCED": "Enforcing limits", "ALERT": "Responding", "INFO": "Monitoring"}.get(status, "Monitoring")

def costs_now(s):
    t = s["tot"]
    cb = t["cb"] + t["pb"] * DEMAND_RATE / 30 + t["pen"]
    co = t["co"] + t["po"] * DEMAND_RATE / 30 - t["dr"]
    sav = cb - co
    return cb, co, sav, 100 * sav / max(cb, 1)

def fast_forward(s, upto):
    rng = np.random.default_rng(5000 + s["day"])
    plan, opt = s["plan"], s["opt"]
    nb = np.clip(1 + rng.normal(0, 0.015, N), 0.95, 1.05)
    no = np.clip(1 + rng.normal(0, 0.015, N), 0.95, 1.05)
    s["real_base"] = np.where(np.arange(N) < upto, plan["base_total"] * nb, 0.0)
    s["real_opt"] = np.where(np.arange(N) < upto, opt["total"] * no, 0.0)
    rb, ro, pr, cap, dr = s["real_base"][:upto], s["real_opt"][:upto], plan["prices"][:upto], plan["cap"][:upto], plan["dr_mask"][:upto]
    s["tot"] = dict(cb=float((rb * DT * pr).sum()), co=float((ro * DT * pr).sum()),
                    pb=float(rb.max()) if upto else 0.0, po=float(ro.max()) if upto else 0.0,
                    eb=float(rb.sum() * DT), eo=float(ro.sum() * DT),
                    co2b=float((rb * DT * CO2[:upto]).sum()), co2o=float((ro * DT * CO2[:upto]).sum()),
                    dr=float(np.maximum(0, (rb - ro)[dr]).sum() * DT * DR_INCENTIVE),
                    pen=float(np.maximum(0, (rb - cap)[dr]).sum() * DT * DR_INCENTIVE),
                    mn=float(np.abs(plan["forecast"][:upto] - rb).sum()), md=float(rb.sum()))

def build_day(s, fast_to, socs=None):
    sc = SCENARIOS[s["params"]["scen"]]
    s["events"] = copy.deepcopy(sc["events"])
    for e in s["events"]:
        e.setdefault("pid", None)
        i0, i1 = int(e["t0"] * 4), int(e["t1"] * 4)
        e["state"] = "done" if i1 <= fast_to else ("active" if i0 <= fast_to else "armed")
    s["plan"] = make_plan(s)
    s["opt"] = optimize(s["plan"], s["params"], 0, None, None, socs, s["overrides"], s["boost"])
    s["proj"] = projections(s["plan"], s["opt"])
    fast_forward(s, fast_to)
    s["idx"] = fast_to

def propose(s, e, title, detail, est, dev, kw):
    s["pid"] += 1
    p = dict(id=s["pid"], title=title, detail=detail, est=round(est), dev=dev, kw=round(kw),
             x0=int(e["t0"] * 4), x1=int(e["t1"] * 4), agent="PLAN", t=f"D{s['day']} {fmt_t(s['idx'])}")
    if e is not None: e["pid"] = p["id"]
    if s["params"]["autopilot"] and dev <= s["params"]["comfort"] and est <= 250:
        do_approve(s, p, auto=True)
    else:
        s["pending"].insert(0, p)
        add_log(s, "PLAN", "Dispatch proposal — human approval required", detail, f"est ${p['est']}", "PENDING")
    return p

def do_approve(s, p, auto=False):
    s["boost"].append(dict(x0=p["x0"], x1=p["x1"]))
    s["pending"] = [q for q in s["pending"] if q["id"] != p["id"]]
    replan(s, "approval", log_it=False)
    add_log(s, "ACT", ("Auto-approved within guardrails" if auto else "Human approved — dispatching") + f" · {p['title']}",
            p["detail"], f"−{p['kw']} kW", "AUTO" if auto else "APPROVED")

def do_reject(s, p):
    s["pending"] = [q for q in s["pending"] if q["id"] != p["id"]]
    add_log(s, "ACT", f"Human rejected · {p['title']}", "Conservative fallback: passive battery only, comfort untouched.",
            f"−${p['est']} forgone", "REJECTED")

def replan(s, reason, log_it=True):
    start = min(s["idx"], N - 1)
    socs = {b["id"]: float(s["opt"]["batt_soc"][b["id"]][max(start - 1, 0)]) for b in BUILDINGS}
    s["opt"] = optimize(s["plan"], s["params"], start, s["opt"], s["real_opt"], socs, s["overrides"], s["boost"])
    s["proj"] = projections(s["plan"], s["opt"])
    s["ver"] += 1
    if s["opt"]["notes"]:
        mx = max(x[1] for x in s["opt"]["notes"])
        add_log(s, "ACT", f"Demand cap enforced · {len(s['opt']['notes'])} intervals", "Flexible loads shed / deferred inside safety bands.",
                f"max −{mx:.0f} kW", "ENFORCED")
    if log_it:
        add_log(s, "PLAN", f"Schedule v{s['ver']} re-optimized", reason, f"proj {money(s['proj']['sav'])}/day", "EXEC")

def inject_spike(s):
    if s["idx"] >= 92:
        st.toast("Too late in the day — spike lands after midnight.", icon="⚠️"); return
    t0 = s["idx"] / 4 + 0.25
    e = dict(kind="cpp", t0=t0, t1=min(24.0, t0 + 2.0), mult=s["params"]["spike"], src="manual", state="armed", pid=None)
    s["events"].append(e)
    old = s["plan"]["prices"].copy()
    s["plan"]["prices"] = build_prices(s["events"], s["params"]["spike"], np.random.default_rng(1000 + s["day"]))
    s["plan"]["prices"][:s["idx"]] = old[:s["idx"]]
    add_log(s, "PRICE", f"Manual price spike ×{e['mult']:.1f} injected", f"{fmt_t(e['t0']*4)}–{fmt_t(e['t1']*4)} real-time market overlay.",
            f"${s['plan']['prices'][int(e['t0']*4)]:.3f}/kWh", "ALERT")
    replan(s, "Price spike detected — arbitrage & curtailment re-solved.")
    w = slice(int(e["t0"] * 4), int(e["t1"] * 4))
    hv = sum(s["plan"]["comps"][b["id"]]["hvac"][w].mean() for b in BUILDINGS)
    propose(s, e, "Curtail HVAC + battery boost into spike",
            f"Coast HVAC −12% and force-discharge portfolio batteries {fmt_t(e['t0']*4)}–{fmt_t(e['t1']*4)}.",
            est=0.12 * hv * 2 * float(s["plan"]["prices"][w].mean()) + 70, dev=1.1 + 0.25 * (e["mult"] - 2), kw=0.12 * hv + 210)
    st.toast("⚡ Price spike injected — agents responding.", icon="⚡")

def trigger_dr(s):
    if s["idx"] >= 90:
        st.toast("Too late in the day for a DR event.", icon="⚠️"); return
    t0 = s["idx"] / 4 + 0.25
    e = dict(kind="dr", t0=t0, t1=min(24.0, t0 + 3.0), capf=0.78, src="utility", state="armed", pid=None)
    s["events"].append(e)
    s["plan"]["cap"] = build_cap(s["events"], s["params"]["cap"])
    s["plan"]["dr_mask"] = dr_mask_of(s["events"])
    add_log(s, "PRICE", "Utility OpenADR event received", f"Curtail to {s['params']['cap']*0.78:,.0f} kW · {fmt_t(e['t0']*4)}–{fmt_t(e['t1']*4)} · $0.50/kWh incentive.",
            "ADR 2.0b", "ALERT")
    replan(s, "Demand-response window added — load shed & battery dispatch re-solved.")
    w = slice(int(e["t0"] * 4), int(e["t1"] * 4))
    gap = float(np.maximum(0, s["plan"]["base_total"][w] - s["plan"]["cap"][w]).sum() * DT)
    propose(s, e, "Enroll portfolio in demand response",
            f"Shed to {s['params']['cap']*0.78:,.0f} kW for {fmt_t(e['t0']*4)}–{fmt_t(e['t1']*4)}; cold-chain & comfort bands preserved.",
            est=gap * DR_INCENTIVE, dev=0.6, kw=gap / max((e["t1"] - e["t0"]), 0.5))
    st.toast("🛑 Demand-response event live — cap tightened.", icon="🛑")

def insight(s, i):
    a = ["SENSE", "PRICE", "PLAN", "ACT"][(i // 8) % 4]
    t = s["tot"]
    if a == "SENSE":
        mape = 100 * t["mn"] / max(t["md"], 1)
        add_log(s, "SENSE", "Nowcast refreshed", f"MAPE {mape:.1f}% · occupancy & weather tracking nominal.", f"{mape:.1f}% MAPE", "INFO")
    elif a == "PRICE":
        nxt = next((k for k in range(i + 1, N) if TIERS[k] != TIERS[i]), N - 1)
        add_log(s, "PRICE", f"Watching {TIERS[i]} ${s['plan']['prices'][i]:.3f}", f"Next tier transition {fmt_t(nxt)}.", "", "INFO")
    elif a == "PLAN":
        head = s["plan"]["cap"][i] - s["opt"]["total"][i]
        add_log(s, "PLAN", f"Schedule v{s['ver']} holding", f"{head:,.0f} kW headroom to demand cap.", f"{head:,.0f} kW", "INFO")
    else:
        add_log(s, "ACT", "Dispatch heartbeat", f"148/148 meters ACK · latency {int(s['rng'].integers(38, 92))} ms.", "148 ACK", "EXEC")

def step_sim(s):
    i = s["idx"]
    plan, opt, t = s["plan"], s["opt"], s["tot"]
    eb = plan["base_total"][i] * float(np.clip(1 + s["rng"].normal(0, 0.015), 0.95, 1.05))
    eo = opt["total"][i] * float(np.clip(1 + s["rng"].normal(0, 0.015), 0.95, 1.05))
    pr = plan["prices"][i]
    s["real_base"][i], s["real_opt"][i] = eb, eo
    t["cb"] += eb * DT * pr; t["co"] += eo * DT * pr
    t["pb"] = max(t["pb"], eb); t["po"] = max(t["po"], eo)
    t["eb"] += eb * DT; t["eo"] += eo * DT
    t["co2b"] += eb * DT * CO2[i]; t["co2o"] += eo * DT * CO2[i]
    if plan["dr_mask"][i]:
        t["dr"] += max(0.0, eb - eo) * DT * DR_INCENTIVE
        t["pen"] += max(0.0, eb - plan["cap"][i]) * DT * DR_INCENTIVE
    t["mn"] += abs(plan["forecast"][i] - eb); t["md"] += eb
    if i > 0 and TIERS[i] != TIERS[i - 1]:
        add_log(s, "PRICE", f"Entered {TIERS[i]} tier", f"Energy now ${pr:.3f}/kWh.", f"${pr:.3f}", "INFO")
    for e in s["events"]:
        i0, i1 = int(e["t0"] * 4), int(e["t1"] * 4)
        if e["state"] == "armed" and i >= i0:
            e["state"] = "active"
            if e["kind"] == "cpp":
                add_log(s, "PRICE", f"CPP event live ×{e.get('mult') or s['params']['spike']:.1f}", "Real-time price overlay active — agents responding.", "ALERT", "ALERT")
            else:
                add_log(s, "PRICE", "DR window active", f"Cap {s['params']['cap']*e['capf']:,.0f} kW · incentive $0.50/kWh.", "ADR", "ALERT")
            if e.get("pid") is None:
                w = slice(i0, i1)
                hv = sum(plan["comps"][b["id"]]["hvac"][w].mean() for b in BUILDINGS)
                if e["kind"] == "cpp":
                    propose(s, e, "Curtail HVAC + battery boost into spike", "Coast HVAC −12%, force-discharge batteries for the event window.",
                            0.12 * hv * (e["t1"] - e["t0"]) * float(plan["prices"][w].mean()) + 70,
                            1.2 + 0.25 * ((e.get("mult") or s["params"]["spike"]) - 2), 0.12 * hv + 210)
                else:
                    gap = float(np.maximum(0, plan["base_total"][w] - plan["cap"][w]).sum() * DT)
                    propose(s, e, "Enroll portfolio in demand response", "Shed to contracted cap; comfort & cold-chain preserved.",
                            gap * DR_INCENTIVE, 0.6, gap / max(e["t1"] - e["t0"], 0.5))
        if e["state"] == "active" and i >= i1:
            e["state"] = "done"
            w = slice(i0, i1)
            saved = float(((s["real_base"][w] - s["real_opt"][w]) * DT * plan["prices"][w]).sum())
            add_log(s, "ACT", "Event settled", f"{fmt_t(i0)}–{fmt_t(i1)} window closed · realized avoidance {money(saved)}.", f"+{money(saved)}", "EXEC")
    for p in list(s["pending"]):
        if s["params"]["autopilot"] and p["dev"] <= s["params"]["comfort"] and p["est"] <= 250:
            do_approve(s, p, auto=True)
        elif i >= p["x1"]:
            s["pending"] = [q for q in s["pending"] if q["id"] != p["id"]]
            add_log(s, "SYS", f"Approval expired · {p['title']}", "Conservative fallback executed; comfort untouched.", "", "INFO")
    if i > 0 and i % 8 == 0:
        insight(s, i)
    s["idx"] = i + 1

def rollover(s):
    cb, co, sav, pct = costs_now(s)
    s["history"].append(dict(day=s["day"], label=SCENARIOS[s["params"]["scen"]]["label"].split("·")[0].strip(),
                             saved=sav, pct=pct, shave=max(0, s["tot"]["pb"] - s["tot"]["po"]),
                             co2=s["tot"]["co2b"] - s["tot"]["co2o"]))
    s["history"] = s["history"][-30:]
    add_log(s, "SYS", f"Day {s['day']} settled", f"Saved {money(sav)} ({pct:.1f}%) · peak shaved {max(0,s['tot']['pb']-s['tot']['po']):,.0f} kW.", money(sav), "EXEC")
    socs = {b["id"]: float(s["opt"]["batt_soc"][b["id"]][N - 1]) for b in BUILDINGS}
    s["day"] += 1
    for p in s["pending"]:
        add_log(s, "SYS", f"Approval carried out · {p['title']}", "Window elapsed at day close.", "", "INFO")
    s["pending"] = []; s["boost"] = []
    build_day(s, 0, socs)
    add_log(s, "SENSE", f"Day {s['day']} forecast published", f"Horizon 24 h · scenario {SCENARIOS[s['params']['scen']]['label']}.", "96 intervals", "INFO")
    add_log(s, "PLAN", f"Schedule v{s['ver']} published", f"Projected savings {money(s['proj']['sav'])} ({s['proj']['pct']:.1f}%).", money(s["proj"]["sav"]), "EXEC")
    add_log(s, "ACT", "Schedule dispatched to 3 facilities", "148/148 meters acknowledged setpoint program.", "148 ACK", "EXEC")
    for e in s["events"]:
        if e["state"] == "armed":
            w = slice(int(e["t0"] * 4), int(e["t1"] * 4))
            hv = sum(s["plan"]["comps"][b["id"]]["hvac"][w].mean() for b in BUILDINGS)
            if e["kind"] == "cpp":
                propose(s, e, "Peak arbitrage · pre-cool + battery discharge", f"Pre-cool 3 h ahead, discharge into {fmt_t(e['t0']*4)}–{fmt_t(e['t1']*4)} spike.",
                        0.12 * hv * (e["t1"] - e["t0"]) * float(s["plan"]["prices"][w].mean()) + 90, 1.7, 0.12 * hv + 260)
            else:
                gap = float(np.maximum(0, s["plan"]["base_total"][w] - s["plan"]["cap"][w]).sum() * DT)
                propose(s, e, "Enroll portfolio in demand response", "Shed to contracted cap during utility window.", gap * DR_INCENTIVE, 0.6, gap / max(e["t1"] - e["t0"], 0.5))
            break

def advance(s, n):
    for _ in range(n):
        if s["idx"] >= N: rollover(s)
        step_sim(s)
    if s["idx"] >= N: rollover(s)

def init_sim():
    params = dict(scen="heatwave", spike=2.8, cap=2000, flex=35, batt=100, comfort=1.0, autopilot=True, speed=2)
    s = dict(day=7, idx=0, running=True, params=params, rng=np.random.default_rng(7),
             log=[], pending=[], pid=0, ver=1, boost=[dict(x0=38, x1=44)], overrides={b["id"]: b["setpoint"] for b in BUILDINGS},
             history=[dict(day=d, label=lbl, saved=sv, pct=pc, shave=sh, co2=c2) for d, lbl, sv, pc, sh, c2 in
                      [(1, "🏙️ Weekday", 862, 14.2, 236, 341), (2, "🏙️ Weekday", 918, 15.1, 258, 366),
                       (3, "🔥 Heatwave", 1404, 19.8, 402, 588), (4, "🛑 Grid emergency", 1236, 18.4, 465, 512),
                       (5, "🛍️ Weekend", 641, 11.6, 174, 248), (6, "❄️ Cold snap", 1089, 16.9, 311, 402)]],
             agents={a: dict(icon=ic, role=rl, tasks=tk, status="Monitoring", last="D7 06:00") for a, ic, rl, tk in
                     [("SENSE", "🔮", "Demand forecasting", 214), ("PRICE", "💹", "Tariff optimization", 187),
                      ("PLAN", "🧠", "Energy scheduling", 162), ("ACT", "🤝", "Facility coordination", 328)]},
             conn={c["id"]: dict(on=True, last="—", ms=0) for c in CONN})
    build_day(s, 40)
    seeds = [("D7 05:30", "SENSE", "Day-ahead forecast published", "96 intervals · weather + occupancy blend · CI band ±7%.", "24 h horizon", "INFO"),
             ("D7 05:45", "PRICE", "TOU schedule loaded", "Off-peak $0.085 · mid $0.16 · on-peak $0.28 · evening CPP risk 62%.", "3 tiers", "INFO"),
             ("D7 06:00", "PLAN", "Optimized schedule v1 published", "Pre-cool 13:00–16:00 · EV fleet → off-peak · battery arbitrage armed.", money(s["proj"]["sav"]) + " proj", "EXEC"),
             ("D7 06:02", "ACT", "Schedule dispatched to 3 facilities", "148/148 smart meters acknowledged setpoint program.", "148 ACK", "EXEC"),
             ("D7 06:15", "ACT", "Off-peak battery charging started", "840 kWh portfolio storage · 420 kW charge rate · $0.085/kWh.", "420 kW", "AUTO"),
             ("D7 07:00", "PRICE", "Entered MID-PEAK tier", "Energy now $0.16/kWh.", "$0.160", "INFO"),
             ("D7 08:30", "SENSE", "Nowcast corrected +2.1%", "Occupancy running above day-ahead model at Meridian Tower.", "+2.1%", "INFO"),
             ("D7 09:30", "PRICE", "CPP event live ×2.2", "Market spike 09:30–11:00 · real-time $0.352/kWh.", "ALERT", "ALERT"),
             ("D7 09:31", "PLAN", "Spike response re-optimized", "Battery discharge + HVAC coast inside comfort band (−0.9°C).", "−286 kW", "AUTO"),
             ("D7 09:32", "ACT", "Curtailment dispatched", "Auto-approved within guardrails · all facilities ACK.", "−286 kW", "AUTO")]
    for t, a, act, det, imp, stt in seeds:
        add_log(s, a, act, det, imp, stt, t=t)
    eve = next(e for e in s["events"] if e["src"] == "forecast")
    s["pid"] += 1
    p = dict(id=s["pid"], title="Evening CPP arbitrage · portfolio",
             detail="Pre-cool Meridian & Harbor to 19.9°C (−1.7°C) 13:00–16:00 · discharge 640 kWh into the 16:00–19:00 spike.",
             est=214, dev=1.7, kw=310, x0=64, x1=76, agent="PLAN", t="D7 09:45")
    eve["pid"] = p["id"]
    s["pending"].insert(0, p)
    add_log(s, "PLAN", "Dispatch proposal — human approval required", p["detail"], "est $214", "PENDING", t="D7 09:45")
    return s

# ---- callbacks ---------------------------------------------------------------------
def cb_pause(): st.session_state.sim["running"] = not st.session_state.sim["running"]
def cb_step(): advance(st.session_state.sim, 1)
def cb_spike(): inject_spike(st.session_state.sim)
def cb_dr(): trigger_dr(st.session_state.sim)
def cb_reset():
    st.session_state.sim = init_sim()
    for k, v in [("ctl_scen", "heatwave"), ("ctl_speed", 2), ("ctl_spike", 2.8), ("ctl_cap", 2000),
                 ("ctl_flex", 35), ("ctl_batt", 100), ("ctl_comfort", 1.0), ("ctl_auto", True)]:
        st.session_state[k] = v
    for b in BUILDINGS:
        st.session_state.pop(f"sp_{b['id']}", None)
    st.toast("Simulation reset — Day 7, 10:00, live.", icon="🔄")
def cb_setpoint(bid):
    s = st.session_state.sim
    b = BMAP[bid]
    val = float(st.session_state[f"sp_{bid}"])
    clamped = float(np.clip(val, b["band"][0], b["band"][1]))
    if clamped != val: st.session_state[f"sp_{bid}"] = clamped
    if abs(clamped - s["overrides"][bid]) > 1e-6:
        s["overrides"][bid] = clamped
        replan(s, f"Manual setpoint {clamped:.1f}°C at {b['name']} — agents adapting.", log_it=False)
        add_log(s, "ACT", f"Manual setpoint override · {b['name']}", f"{clamped:.1f}°C · safety-clamped to {b['band'][0]}–{b['band'][1]}°C.",
                f"{clamped:.1f}°C", "EXEC", bldg=b["name"])

# ---- render helpers ------------------------------------------------------------------
def lay(fig, h, legend=True):
    fig.update_layout(height=h, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(12,20,38,0.5)",
                      font=dict(family="Space Grotesk, Inter, sans-serif", color="#C7D2E8", size=11),
                      margin=dict(l=10, r=10, t=46 if legend else 16, b=8),
                      showlegend=legend, legend=dict(orientation="h", y=1.16, x=0, font=dict(size=10)),
                      hoverlabel=dict(bgcolor="#101B33", bordercolor="#22D3EE", font=dict(color="#E8EDF7", size=11)),
                      xaxis=dict(gridcolor="rgba(139,150,173,.12)", zeroline=False),
                      yaxis=dict(gridcolor="rgba(139,150,173,.12)", zeroline=False))
    return fig

def show_fig(fig, key):
    st.plotly_chart(fig, key=key, config={"displayModeBar": False}, **FW)

def x_hours(fig):
    fig.update_xaxes(range=[0, 24], tickvals=list(range(0, 25, 3)), ticktext=[f"{h:02d}:00" for h in range(0, 25, 3)])

def fig_power(s):
    plan, opt, idx = s["plan"], s["opt"], s["idx"]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=HOURS, y=plan["fhi"], line=dict(width=0), showlegend=False, hoverinfo="skip"), secondary_y=False)
    fig.add_trace(go.Scatter(x=HOURS, y=plan["flo"], fill="tonexty", fillcolor="rgba(167,139,250,0.10)", line=dict(width=0),
                             showlegend=False, hoverinfo="skip"), secondary_y=False)
    fig.add_trace(go.Scatter(x=HOURS, y=plan["forecast"], name="Forecast", line=dict(color=P["violet"], width=1.4, dash="dot"),
                             hovertemplate="%{x:.2f}h · %{y:.0f} kW forecast<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=HOURS, y=plan["base_total"], name="Baseline · unmanaged", line=dict(color=P["rose"], width=1.8),
                             hovertemplate="%{x:.2f}h · %{y:.0f} kW baseline<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=HOURS[:idx], y=s["real_opt"][:idx], name="GridPilot · metered", fill="tozeroy",
                             fillcolor="rgba(34,211,238,0.10)", line=dict(color=P["cyan"], width=3),
                             hovertemplate="%{x:.2f}h · %{y:.0f} kW metered<extra></extra>"), secondary_y=False)
    st0 = max(idx - 1, 0)
    fig.add_trace(go.Scatter(x=HOURS[st0:], y=opt["total"][st0:], name="GridPilot · plan", line=dict(color=P["cyan"], width=2, dash="dash"),
                             hovertemplate="%{x:.2f}h · %{y:.0f} kW planned<extra></extra>"), secondary_y=False)
    fig.add_trace(go.Scatter(x=HOURS, y=plan["prices"], name="Real-time price", line=dict(color=P["amber"], width=2, shape="hv"),
                             hovertemplate="%{x:.2f}h · $%{y:.3f}/kWh<extra></extra>"), secondary_y=True)
    for e in s["events"]:
        c = P["red"] if e["kind"] == "cpp" else P["amber"]
        fig.add_vrect(x0=e["t0"], x1=e["t1"], fillcolor=c, opacity=0.16 if e["state"] == "active" else 0.07, layer="below", line_width=0)
        lbl = f"CPP ×{e.get('mult') or s['params']['spike']:.1f}" if e["kind"] == "cpp" else "DR"
        fig.add_annotation(x=(e["t0"] + e["t1"]) / 2, y=0.97, yref="paper", text=lbl, showarrow=False, font=dict(size=9, color=c))
    fig.add_vline(x=idx * DT, line=dict(color=P["cyan"], width=1.2, dash="dot"))
    fig.add_annotation(x=idx * DT, y=1.06, yref="paper", text="NOW", showarrow=False, font=dict(size=9, color=P["cyan"]))
    lay(fig, 370)
    x_hours(fig)
    fig.update_yaxes(title_text="kW", range=[0, float(plan["base_total"].max()) * 1.12], secondary_y=False)
    fig.update_yaxes(title_text="$/kWh", tickprefix="$", range=[0, float(plan["prices"].max()) * 1.3],
                     showgrid=False, secondary_y=True)
    return fig

def fig_cum(s):
    idx = s["idx"]
    cb = np.cumsum(s["real_base"][:idx] * DT * s["plan"]["prices"][:idx])
    co = np.cumsum(s["real_opt"][:idx] * DT * s["plan"]["prices"][:idx])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=HOURS[:idx], y=co, name="GridPilot", line=dict(color=P["lime"], width=2.5),
                             hovertemplate="%{x:.2f}h · $%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=HOURS[:idx], y=cb, name="Baseline", fill="tonexty", fillcolor="rgba(163,230,53,0.10)",
                             line=dict(color=P["rose"], width=2), hovertemplate="%{x:.2f}h · $%{y:,.0f}<extra></extra>"))
    lay(fig, 300)
    x_hours(fig)
    fig.update_yaxes(tickprefix="$")
    return fig

def fig_price(s):
    fig = go.Figure()
    for t0, t1, c in [(0, 7, P["blue"]), (16, 22, P["amber"]), (22, 24, P["blue"])]:
        fig.add_vrect(x0=t0, x1=t1, fillcolor=c, opacity=0.06, layer="below", line_width=0)
    fig.add_trace(go.Scatter(x=HOURS, y=s["plan"]["prices"], name="$/kWh", line=dict(color=P["amber"], width=2.2, shape="hv"),
                             hovertemplate="%{x:.2f}h · $%{y:.3f}<extra></extra>"))
    for e in s["events"]:
        c = P["red"] if e["kind"] == "cpp" else P["amber"]
        fig.add_vrect(x0=e["t0"], x1=e["t1"], fillcolor=c, opacity=0.15, layer="below", line_width=0)
    fig.add_vline(x=s["idx"] * DT, line=dict(color=P["cyan"], width=1.2, dash="dot"))
    lay(fig, 260, legend=False)
    x_hours(fig)
    fig.update_yaxes(tickprefix="$")
    return fig

def fig_twin(s, bid):
    co, cb = s["opt"]["comps"][bid], s["plan"]["b_total"][bid]
    colors = dict(base=P["slate"], occ=P["blue"], hvac=P["cyan"], refrig=P["teal"], ev=P["violet"])
    names = dict(base="Base load", occ="Occupancy loads", hvac="HVAC", refrig="Refrigeration", ev="EV charging")
    fig = go.Figure()
    for k in ["base", "occ", "hvac", "refrig", "ev"]:
        if co[k].max() > 1:
            fig.add_trace(go.Scatter(x=HOURS, y=co[k], name=names[k], stackgroup="one", mode="lines",
                                     line=dict(width=0.5, color=colors[k]), fillcolor=rgba(colors[k], 0.55),
                                     hovertemplate=names[k] + " · %{y:.0f} kW<extra></extra>"))
    fig.add_trace(go.Scatter(x=HOURS, y=s["opt"]["batt_kw"][bid], name="Battery ±", line=dict(color=P["lime"], width=2),
                             hovertemplate="Battery %{y:.0f} kW<extra></extra>"))
    fig.add_trace(go.Scatter(x=HOURS, y=cb, name="Baseline total", line=dict(color=P["rose"], width=1.6, dash="dash"),
                             hovertemplate="Baseline %{y:.0f} kW<extra></extra>"))
    fig.add_vline(x=s["idx"] * DT, line=dict(color=P["cyan"], width=1.2, dash="dot"))
    lay(fig, 320)
    x_hours(fig)
    fig.update_yaxes(title_text="kW")
    return fig

def fig_occ(s, bid):
    fig = go.Figure(go.Scatter(x=HOURS, y=s["plan"]["occ"][bid] * 100, fill="tozeroy", line=dict(color=P["violet"], width=2),
                               fillcolor="rgba(167,139,250,0.15)", hovertemplate="%{x:.2f}h · %{y:.0f}% occupied<extra></extra>"))
    fig.add_vline(x=s["idx"] * DT, line=dict(color=P["cyan"], width=1.2, dash="dot"))
    lay(fig, 150, legend=False)
    x_hours(fig)
    fig.update_yaxes(ticksuffix="%", range=[0, 120])
    return fig

def fig_hist(s):
    hist = s["history"] + [dict(day=s["day"], saved=costs_now(s)[2], pct=costs_now(s)[3], label="today")]
    fig = go.Figure(go.Bar(x=[f"D{h['day']}" for h in hist], y=[h["saved"] for h in hist],
                           marker_color=[P["cyan"]] * len(s["history"]) + [P["lime"]],
                           text=[f"{h['pct']:.0f}%" for h in hist], textposition="outside",
                           textfont=dict(color="#C7D2E8", size=10),
                           hovertemplate="%{x} · $%{y:,.0f} saved<extra></extra>"))
    lay(fig, 260, legend=False)
    fig.update_yaxes(tickprefix="$")
    return fig

def meter(label, val, pct, color, sub):
    pct = float(np.clip(pct, 0, 100))
    return (f'<div class="meter"><div class="mtop"><span>{label}</span><b>{val}</b></div>'
            f'<div class="mbar"><div class="mfill" style="width:{pct:.0f}%;background:linear-gradient(90deg,{color},{rgba(color, 0.53)})"></div></div>'
            f'<div class="msub">{sub}</div></div>')

def feed_rows(entries):
    rows = []
    for e in entries:
        imp = f'<span class="fimpact">{e["impact"]}</span>' if e["impact"] else ""
        rows.append(f'<div class="frow"><span class="ftime">{e["t"]}</span>{badge(e["agent"])}'
                    f'<span class="fbody"><b>{e["action"]}</b><div class="fdetail">{e["detail"]} · {e["bldg"]}</div></span>'
                    f'{imp}{chip(e["status"])}</div>')
    return "".join(rows)

def strip_html(s):
    i = i_now(s)
    cb, co, sav, pct = costs_now(s)
    alltime = sum(h["saved"] for h in s["history"]) + sav
    pr = s["plan"]["prices"][i]
    active_cpp = any(e["kind"] == "cpp" and e["state"] == "active" for e in s["events"])
    pc = P["red"] if active_cpp else TIER_C[TIERS[i]]
    eo = s["real_opt"][i] if s["real_opt"][i] > 0 else s["opt"]["total"][i]
    live = '<span class="dot"></span>LIVE' if s["running"] else '<span class="dot off"></span>PAUSED'
    auto = "AUTOPILOT ON" if s["params"]["autopilot"] else "HUMAN-IN-LOOP"
    ac = P["teal"] if s["params"]["autopilot"] else P["amber"]
    pend = (f'<span class="spill" style="color:{P["amber"]};border-color:{rgba(P["amber"], 0.4)};background:{rgba(P["amber"], 0.07)}">🔔 {len(s["pending"])} APPROVAL</span>'
            if s["pending"] else "")
    return (f'<div class="strip"><span class="clock">DAY {s["day"]} · {fmt_t(s["idx"])}</span>'
            f'<span class="spill" style="color:{P["lime"]};border-color:{rgba(P["lime"], 0.35)};background:{rgba(P["lime"], 0.06)}">{live}</span>'
            f'<span class="spill" style="color:{pc};border-color:{rgba(pc, 0.4)};background:{rgba(pc, 0.07)}">${pr:.3f}/kWh · {TIERS[i]}</span>'
            f'<span class="spill" style="color:{P["cyan"]};border-color:{rgba(P["cyan"], 0.35)};background:{rgba(P["cyan"], 0.06)}">{eo/1000:.2f} MW NOW</span>'
            f'<span class="spill" style="color:{P["blue"]};border-color:{rgba(P["blue"], 0.35)};background:{rgba(P["blue"], 0.06)}">{SCENARIOS[s["params"]["scen"]]["wx"]}</span>'
            f'<span class="spill" style="color:{ac};border-color:{rgba(ac, 0.35)};background:{rgba(ac, 0.06)}">{auto}</span>'
            f'<span class="spill" style="color:{P["lime"]};border-color:{rgba(P["lime"], 0.35)};background:{rgba(P["lime"], 0.06)}">Σ SAVED {money(alltime)}</span>{pend}</div>')

def banner_html(s):
    out = []
    for e in s["events"]:
        if e["state"] == "active":
            if e["kind"] == "cpp":
                out.append(f'<div class="banner cpp">⚠ CRITICAL PRICE EVENT ×{e.get("mult") or s["params"]["spike"]:.1f} · {fmt_t(e["t0"]*4)}–{fmt_t(e["t1"]*4)} · agents curtailing & discharging storage</div>')
            else:
                out.append(f'<div class="banner dr">🛑 DEMAND RESPONSE ACTIVE · cap {s["params"]["cap"]*e["capf"]:,.0f} kW · {fmt_t(e["t0"]*4)}–{fmt_t(e["t1"]*4)} · earning $0.50/kWh incentive</div>')
    nxt = next((e for e in s["events"] if e["state"] == "armed"), None)
    if nxt:
        lbl = f"CPP ×{nxt.get('mult') or s['params']['spike']:.1f} forecast" if nxt["kind"] == "cpp" else "Utility DR event"
        out.append(f'<div class="banner next">🛰 Next: {lbl} {fmt_t(nxt["t0"]*4)}–{fmt_t(nxt["t1"]*4)} — pre-cool & storage armed · schedule v{s["ver"]}</div>')
    return "".join(out)

def kpis_html(s):
    cb, co, sav, pct = costs_now(s)
    t = s["tot"]
    mape = 100 * t["mn"] / max(t["md"], 1)
    shave = max(0.0, t["pb"] - t["po"])
    co2 = t["co2b"] - t["co2o"]
    cards = [("Baseline cost · to date", money(cb), "energy + demand + penalties", P["rose"]),
             ("GridPilot cost · to date", money(co), f"−{pct:.1f}% vs baseline", P["cyan"]),
             ("Saved today", money(sav), f"proj. full-day {money(s['proj']['sav'])}", P["lime"]),
             ("Peak shaved", f"{shave:,.0f} kW", f"cap {s['params']['cap']:,} kW", P["amber"]),
             ("CO₂ avoided", f"{co2:,.0f} kg", "grid-intensity weighted", P["teal"]),
             ("Forecast MAPE", f"{mape:.1f}%", "day-ahead vs metered", P["violet"])]
    return '<div class="kgrid">' + "".join(
        f'<div class="kcard" style="--acc:{c}"><div class="klabel">{l}</div><div class="kval">{v}</div><div class="ksub">{sub}</div></div>'
        for l, v, sub, c in cards) + "</div>"

def meters_html(s):
    i = i_now(s)
    plan, opt = s["plan"], s["opt"]
    eo = s["real_opt"][i] if s["real_opt"][i] > 0 else opt["total"][i]
    cap = plan["cap"][i]
    util = 100 * eo / cap
    cc = P["red"] if util > 97 else (P["amber"] if util > 85 else P["cyan"])
    worst_b, margin = BUILDINGS[0], 1e9
    for b in BUILDINGS:
        sp = opt["setpoints"][b["id"]][i]
        m = min(sp - b["band"][0], b["band"][1] - sp)
        if m < margin: margin, worst_b = m, b
    half = (worst_b["band"][1] - worst_b["band"][0]) / 2
    cpct = 100 * (1 - margin / half)
    temp = cold_temp(s)
    tpct = 100 * (temp + 21) / 6
    tc = P["red"] if temp > -15.6 else (P["amber"] if temp > -16.5 else P["blue"])
    ev_tot = sum(plan["comps"][b["id"]]["ev"].sum() for b in BUILDINGS)
    ev_done = sum(opt["comps"][b["id"]]["ev"][:s["idx"]].sum() for b in BUILDINGS)
    evp = 100 * ev_done / max(ev_tot, 1)
    bs = s["params"]["batt"] / 100
    capk = sum(b["batt_kwh"] for b in BUILDINGS) * bs
    soc = (sum(opt["batt_soc"][b["id"]][i] * b["batt_kwh"] * bs for b in BUILDINGS) / capk * 100) if capk > 1 else 0
    return ('<div class="mgrid">'
            + meter("DEMAND CAP", f"{util:.0f}%", util, cc, f"{eo:,.0f} / {cap:,.0f} kW")
            + meter("COMFORT BAND", f"±{margin:.1f}°C", cpct, P["lime"], f"tightest: {worst_b['name']}")
            + meter("COLD CHAIN", f"{temp:.1f}°C", tpct, tc, "limit −15.0°C · frozen")
            + meter("EV CHARGE", f"{evp:.0f}%", evp, P["violet"], "fleet + plaza · by 23:00")
            + meter("STORAGE SOC", f"{soc:.0f}%", soc, P["teal"], f"{capk:,.0f} kWh portfolio")
            + "</div>")

def tou_html(s):
    i = i_now(s)
    cells = []
    for h in range(24):
        pr, tn = tou(h + 0.5)
        ev = any(e["t0"] <= h + 0.5 < e["t1"] for e in s["events"])
        for e in s["events"]:
            if e["kind"] == "cpp" and e["t0"] <= h + 0.5 < e["t1"]:
                pr *= (e.get("mult") or s["params"]["spike"])
        c = TIER_C[tn]
        cur = " tcur" if h == i // 4 else ""
        dot = '<span class="tevent"></span>' if ev else ""
        cells.append(f'<div class="tcell{cur}" style="background:{rgba(c, 0.13)};border-color:{rgba(c, 0.27)}" title="{tn}">${dot}<div class="th">{h:02d}</div><div class="tp">{pr:.2f}</div></div>')
    return '<div class="tou">' + "".join(cells) + "</div>"

# ---- views ---------------------------------------------------------------------------
def view_live(s):
    md(strip_html(s)); md(banner_html(s)); md(kpis_html(s))
    md('<div class="sec"><span class="sectitle">Portfolio power · baseline vs optimized</span><span class="secnote">3 facilities · 15-min intervals · 148 meters</span></div>')
    show_fig(fig_power(s), "f_power")
    st.caption("Solid cyan = metered · dashed cyan = agent plan · rose = unmanaged baseline · violet band = day-ahead forecast ±CI · amber = real-time $/kWh.")
    c1, c2 = st.columns([1.5, 1])
    with c1:
        md('<div class="sec"><span class="sectitle">Cumulative energy spend</span><span class="secnote">green gap = realized savings</span></div>')
        show_fig(fig_cum(s), "f_cum")
    with c2:
        md('<div class="sec"><span class="sectitle">Live dispatch feed</span><span class="secnote">newest first</span></div>')
        md(f'<div class="feed">{feed_rows(s["log"][:6])}</div>')
        if s["pending"]:
            md(f'<div class="hint">🔔 {len(s["pending"])} dispatch awaiting human approval — open <b>🤖 Agent Console</b> to approve or reject.</div>')
    md('<div class="sec"><span class="sectitle">Safety constraints · live margins</span><span class="secnote">hard limits enforced by ACT agent</span></div>')
    md(meters_html(s))

def view_twin(s):
    bid = st.radio("Facility", [b["id"] for b in BUILDINGS], format_func=lambda x: f"{BMAP[x]['icon']} {BMAP[x]['name']}",
                   horizontal=True, key="twin_b", label_visibility="collapsed")
    b = BMAP[bid]
    i = i_now(s)
    md(f'<div class="facts"><span class="fact">TYPE <b>{b["kind"]}</b></span><span class="fact">AREA <b>{b["area"]}</b></span>'
       f'<span class="fact">FLOORS <b>{b["floors"]}</b></span><span class="fact">METERS <b>{b["meters"]}</b></span>'
       f'<span class="fact">STORAGE <b>{b["batt_kwh"]*s["params"]["batt"]/100:,.0f} kWh / {b["batt_kw"]*s["params"]["batt"]/100:,.0f} kW</b></span>'
       f'<span class="fact">NOW <b>{s["opt"]["b_total"][bid][i]:,.0f} kW</b></span></div>')
    c1, c2 = st.columns([1.5, 1])
    with c1:
        md('<div class="sec"><span class="sectitle">Optimized load composition</span><span class="secnote">stacked = flexible equipment · lime = battery ±</span></div>')
        show_fig(fig_twin(s, bid), "f_twin")
    with c2:
        md('<div class="sec"><span class="sectitle">Occupancy schedule</span></div>')
        show_fig(fig_occ(s, bid), "f_occ")
        sp = s["opt"]["setpoints"][bid][i]
        cold_fact = f'<span class="fact">COLD ROOM <b>{cold_temp(s):.1f}°C</b></span>' if bid == "northgate" else ""
        md(f'<div class="facts"><span class="fact">ZONE TEMP <b>{sp + 0.15*math.sin(i*0.9):.1f}°C</b></span>'
           f'<span class="fact">SETPOINT <b>{sp:.1f}°C</b></span><span class="fact">BAND <b>{b["band"][0]}–{b["band"][1]}°C</b></span>'
           + cold_fact + "</div>")
        st.slider(f"Manual setpoint override · {b['name']} (°C)", b["band"][0], b["band"][1],
                  float(s["overrides"][bid]), 0.1, key=f"sp_{bid}", on_change=cb_setpoint, args=(bid,))
        st.caption("Coordinator clamps overrides to the safety band and re-solves the schedule instantly. Baseline stays the unmanaged reference.")
    md('<div class="sec"><span class="sectitle">Equipment registry · live dispatch state</span><span class="secnote">rated kW · current draw · agent mode</span></div>')
    co, cb = s["opt"]["comps"][bid], s["plan"]["comps"][bid]
    groups = {}
    for _, rated, g in b["assets"]: groups[g] = groups.get(g, 0) + rated
    rows = []
    for name, rated, g in b["assets"]:
        now = co[g][i] * rated / max(groups[g], 1)
        base = cb[g][i] * rated / max(groups[g], 1)
        if g == "ev": mode, mc, stt = "FLEX", P["violet"], ("Charging" if now > 1 else "Deferred")
        elif g == "refrig": mode, mc, stt = "THERMAL", P["teal"], ("Thermal shift" if now < base * 0.94 else "Nominal")
        elif g == "hvac":
            mode, mc = "FLEX", P["cyan"]
            stt = "Pre-cooling" if now > base * 1.06 else ("Coasting" if now < base * 0.94 else "Nominal")
        else: mode, mc, stt = "FIXED", P["slate"], "Nominal"
        rows.append(f'<tr><td>{name}</td><td>{rated} kW</td><td>{now:,.0f} kW</td>'
                    f'<td><span class="chip" style="color:{mc};border-color:{rgba(mc, 0.35)};background:{rgba(mc, 0.08)}">{mode}</span></td>'
                    f'<td>{stt}</td></tr>')
    md('<table class="tbl"><tr><th>Asset</th><th>Rated</th><th>Live draw</th><th>Flex class</th><th>Agent mode</th></tr>' + "".join(rows) + "</table>")

def view_console(s):
    md('<div class="sec"><span class="sectitle">Agent fleet</span><span class="secnote">autonomous · guardrailed · auditable</span></div>')
    mape = 100 * s["tot"]["mn"] / max(s["tot"]["md"], 1)
    i = i_now(s)
    metrics = {"SENSE": f"MAPE {mape:.1f}%", "PRICE": f"{TIERS[i]} ${s['plan']['prices'][i]:.3f}",
               "PLAN": f"v{s['ver']} · proj {money(s['proj']['sav'])}", "ACT": "148/148 meters ACK"}
    cards = []
    for a, ag in s["agents"].items():
        c = AGENT_C[a]
        stchip = chip(STATUS_CHIP.get(ag["status"], "INFO"), ag["status"].upper())
        cards.append(f'<div class="acard" style="--acc:{c}"><span class="aicon">{ag["icon"]}</span> <span class="aname">{a}</span>'
                     f'<div class="arole">{ag["role"]}</div>{stchip}'
                     f'<div class="ameta">tasks {ag["tasks"]}<br>last {ag["last"]}<br><span style="color:{c}">{metrics[a]}</span></div></div>')
    md('<div class="acards">' + "".join(cards) + "</div>")
    md(f'<div class="guard"><span class="gchip">🛡 hard demand cap {s["params"]["cap"]:,} kW</span>'
       f'<span class="gchip">🌡 comfort ±{s["params"]["comfort"]:.1f}°C auto-budget</span>'
       f'<span class="gchip">❄ cold chain ≤ −15.0°C</span><span class="gchip">🔋 SOC 10–95%</span>'
       f'<span class="gchip">🚐 EV ≥95% by deadline</span><span class="gchip">💵 auto-impact ≤ $250</span></div>')
    md('<div class="sec"><span class="sectitle">Human approvals</span><span class="secnote">required when guardrails are exceeded</span></div>')
    action = None
    if not s["pending"]:
        md('<div class="hint">✅ No dispatch awaiting approval. New proposals appear when spikes, DR events or high-impact arbitrages are detected.</div>')
    for p in list(s["pending"]):
        md(f'<div class="apcard"><div class="aptitle">🔔 {p["title"]}</div><div class="apdetail">{p["detail"]}</div>'
           f'<div class="apmeta"><span class="gchip">est +${p["est"]}</span><span class="gchip">comfort dev {p["dev"]:.1f}°C</span>'
           f'<span class="gchip">−{p["kw"]} kW</span><span class="gchip">{fmt_t(p["x0"])}–{fmt_t(p["x1"])}</span>'
           f'<span class="gchip">expires {fmt_t(p["x1"])}</span></div></div>')
        b1, b2 = st.columns(2)
        if b1.button("✅ Approve & dispatch", key=f"ap{p['id']}", type="primary", **BW): action = ("ok", p)
        if b2.button("✖ Reject — keep conservative", key=f"rj{p['id']}", **BW): action = ("no", p)
    if action:
        if action[0] == "ok":
            do_approve(s, action[1]); st.toast("Approved — ACT agent dispatching to facilities.", icon="✅")
        else:
            do_reject(s, action[1]); st.toast("Rejected — conservative fallback logged.", icon="✖")
        frag_rerun()
    md('<div class="sec"><span class="sectitle">Decision log</span><span class="secnote">immutable audit trail · newest first</span></div>')
    f = st.selectbox("Filter by agent", ["All agents", "SENSE", "PRICE", "PLAN", "ACT", "SYS"], key="logf", label_visibility="collapsed")
    entries = s["log"] if f == "All agents" else [e for e in s["log"] if e["agent"] == f]
    md(f'<div class="logwrap">{feed_rows(entries[:60])}</div>')

def view_market(s):
    md('<div class="sec"><span class="sectitle">Time-of-use tariff map</span><span class="secnote">outlined cell = current hour · red dot = event overlay</span></div>')
    md(tou_html(s))
    md(f'<div class="facts"><span class="fact">DEMAND CHARGE <b>${DEMAND_RATE:.0f}/kW-month</b></span>'
       f'<span class="fact">DR INCENTIVE <b>${DR_INCENTIVE:.2f}/kWh</b></span>'
       f'<span class="fact">DR PENALTY <b>${DR_INCENTIVE:.2f}/kWh over cap</b></span>'
       f'<span class="fact">EVENTS TODAY <b>{len(s["events"])}</b></span>'
       f'<span class="fact">DR CREDIT SO FAR <b>{money(s["tot"]["dr"])}</b></span></div>')
    show_fig(fig_price(s), "f_price")
    md('<div class="sec"><span class="sectitle">Baseline vs optimized · full-day projection</span><span class="secnote">energy + demand allocation · schedule v' + str(s["ver"]) + '</span></div>')
    rows = []
    for b in BUILDINGS:
        pr = s["proj"]["per"][b["id"]]
        sav = pr["cb"] - pr["co"]
        rows.append(f'<tr><td>{b["icon"]} {b["name"]}</td><td>{money(pr["cb"])}</td><td>{money(pr["co"])}</td>'
                    f'<td style="color:{P["lime"]}">{money(sav)} · {100*sav/max(pr["cb"],1):.1f}%</td>'
                    f'<td>{pr["pb"]:,.0f} → {pr["po"]:,.0f} kW</td></tr>')
    pj = s["proj"]
    rows.append(f'<tr><td><b>⚡ PORTFOLIO</b></td><td><b>{money(pj["cb"])}</b></td><td><b>{money(pj["co"])}</b></td>'
                f'<td style="color:{P["lime"]}"><b>{money(pj["sav"])} · {pj["pct"]:.1f}%</b></td>'
                f'<td><b>{pj["pb"]:,.0f} → {pj["po"]:,.0f} kW</b></td></tr>')
    md('<table class="tbl"><tr><th>Facility</th><th>Baseline / day</th><th>GridPilot / day</th><th>Savings</th><th>Peak reduction</th></tr>' + "".join(rows) + "</table>")
    st.caption(f"Portfolio projection includes DR credit {money(pj['credit'])} and baseline non-compliance penalty {money(pj['pen'])}. CO₂ avoided (proj.): {pj['co2']:,.0f} kg.")
    md('<div class="sec"><span class="sectitle">Savings history</span><span class="secnote">lime bar = today, live</span></div>')
    show_fig(fig_hist(s), "f_hist")

def view_integrations(s):
    md('<div class="sec"><span class="sectitle">Integration layer</span><span class="secnote">sandbox connectors · designed for smart-meter rollout</span></div>')
    cols = st.columns(2)
    for k, c in enumerate(CONN):
        cs = s["conn"][c["id"]]
        with cols[k % 2]:
            dotc = P["lime"] if cs["on"] else P["slate"]
            md(f'<div class="conn"><div class="cname">{c["name"]}</div><div class="cproto">{c["proto"]}</div>'
               f'<div class="cend">{c["end"]}</div><div class="cend">{c["note"]}</div>'
               f'<div class="cend" style="margin-top:5px"><span style="color:{dotc}">●</span> {"SIMULATED LINK" if cs["on"] else "DISABLED"} · last test: {cs["last"]}</div></div>')
            t1, t2 = st.columns(2)
            on = t1.toggle("Enabled", value=cs["on"], key=f"conn_{c['id']}")
            if on != cs["on"]:
                cs["on"] = on
                add_log(s, "SYS", f"{c['name']} {'enabled' if on else 'disabled'}", "Connector configuration updated.", "", "INFO")
            if t2.button("🔌 Test connection", key=f"test_{c['id']}", **BW):
                time.sleep(0.45)
                ms = int(s["rng"].integers(38, 180))
                cs["last"] = f"OK · {ms} ms"
                add_log(s, "SYS", f"Handshake OK · {c['name']}", f"TLS 1.3 · {c['proto']} · round-trip {ms} ms.", f"{ms} ms", "EXEC")
                st.toast(f"{c['name']} — handshake OK ({ms} ms)", icon="🔌")
    md('<div class="sec"><span class="sectitle">Live meter payload · ANSI C12.19 style</span><span class="secnote">exactly what the gateway will publish</span></div>')
    i = i_now(s)
    payload = dict(gateway="GP-SANDBOX-01", ts=f"day{s['day']}T{fmt_t(s['idx'])}:00", interval_min=15, readings=[
        dict(meter_id=f"GM-{1000+k}", facility=b["name"], kw=round(float(s["opt"]["b_total"][b["id"]][i]), 1),
             kwh_interval=round(float(s["opt"]["b_total"][b["id"]][i]) * DT, 2), voltage_v=480, power_factor=0.97,
             quality="REVENUE-GRADE", tariff=TIERS[i], price_usd_kwh=round(float(s["plan"]["prices"][i]), 4))
        for k, b in enumerate(BUILDINGS)])
    md(f'<div class="codebox">{json.dumps(payload, indent=2)}</div>')
    md('<div class="sec"><span class="sectitle">Export current state</span><span class="secnote">realized + planned · reflects live simulation</span></div>')
    df = pd.DataFrame(dict(interval=np.arange(N), time=[fmt_t(k) for k in range(N)], tier=TIERS,
                           price_usd_kwh=np.round(s["plan"]["prices"], 4), cap_kw=np.round(s["plan"]["cap"], 0),
                           baseline_kw=np.round(s["plan"]["base_total"], 1), optimized_plan_kw=np.round(s["opt"]["total"], 1),
                           forecast_kw=np.round(s["plan"]["forecast"], 1),
                           metered_baseline_kw=np.round(s["real_base"], 1), metered_optimized_kw=np.round(s["real_opt"], 1),
                           event=["CPP" if any(e["kind"] == "cpp" and e["t0"] <= h < e["t1"] for e in s["events"])
                                  else ("DR" if s["plan"]["dr_mask"][k] else "") for k, h in enumerate(HOURS)]))
    ev_out = []
    for e in s["events"]:
        d = dict(kind=e["kind"], t0=e["t0"], t1=e["t1"], src=e["src"], state=e["state"])
        if e["kind"] == "cpp": d["mult"] = e.get("mult") or s["params"]["spike"]
        else: d["cap_factor"] = e["capf"]
        ev_out.append(d)
    sched = dict(generated=f"day{s['day']} {fmt_t(s['idx'])}", scenario=s["params"]["scen"], schedule_version=s["ver"],
                 parameters=s["params"], constraints=dict(demand_cap_kw=s["params"]["cap"], comfort_budget_c=s["params"]["comfort"],
                                                          cold_chain_max_c=-15.0, soc_bounds=[0.10, 0.95]),
                 events=ev_out,
                 portfolio=dict(baseline_kw=s["plan"]["base_total"].round(1).tolist(), optimized_kw=s["opt"]["total"].round(1).tolist(),
                                prices_usd_kwh=s["plan"]["prices"].round(4).tolist()),
                 buildings=[dict(id=b["id"], name=b["name"], schedule_kw=s["opt"]["b_total"][b["id"]].round(1).tolist(),
                                 setpoints_c=s["opt"]["setpoints"][b["id"]].round(1).tolist(),
                                 battery_soc=s["opt"]["batt_soc"][b["id"]].round(3).tolist()) for b in BUILDINGS])
    d1, d2 = st.columns(2)
    d1.download_button("⬇ Interval report (CSV)", df.to_csv(index=False).encode(), f"gridpilot_day{s['day']}_report.csv", "text/csv", **DW)
    d2.download_button("⬇ Optimized schedule (JSON)", json.dumps(sched, indent=2, default=float).encode(), f"gridpilot_day{s['day']}_schedule.json", "application/json", **DW)
    with st.expander("🗺 Deployment roadmap · from sandbox to smart meters"):
        st.markdown("""
1. **Meter install** — revenue-grade meters + MQTT gateway; shadow-mode ingestion, zero control.
2. **Shadow mode (2 weeks)** — agents forecast & propose; every dispatch logged, nothing actuated. Validate MAPE < 8%.
3. **Advisory mode** — operators approve every dispatch; OpenADR VEN registered with the utility.
4. **Guardrailed autonomy** — auto-approve inside comfort, cold-chain, SOC and impact budgets; humans handle exceptions.
5. **Fleet rollout** — replicate the twin per facility; historian + webhooks feed ESG and billing systems.
        """)

# ---- live fragment ---------------------------------------------------------------------
@_frag
def live_zone():
    s = st.session_state.sim
    nav = st.radio("View", ["⚡ Live Grid", "🏙 Digital Twin", "🤖 Agent Console", "💹 Markets & Tariffs", "🔌 Integrations & Export"],
                   horizontal=True, key="nav", label_visibility="collapsed")
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("⏸ Pause" if s["running"] else "▶ Resume", key="f_pause", **BW): cb_pause()
    if c2.button("⚡ Inject price spike", key="f_spike", **BW): cb_spike()
    if c3.button("🛑 Trigger demand response", key="f_dr", **BW): cb_dr()
    if c4.button("⏭ Step +15 min", key="f_step", **BW): cb_step()
    if s["running"]:
        advance(s, s["params"]["speed"])
    if nav == "⚡ Live Grid": view_live(s)
    elif nav == "🏙 Digital Twin": view_twin(s)
    elif nav == "🤖 Agent Console": view_console(s)
    elif nav == "💹 Markets & Tariffs": view_market(s)
    else: view_integrations(s)

# ---- sidebar ----------------------------------------------------------------------------
def sidebar():
    s = st.session_state.sim
    p = s["params"]
    with st.sidebar:
        md('<div style="font-family:Space Grotesk;font-weight:700;font-size:1.1rem;color:#E8EDF7">⚡ GRID<span style="background:linear-gradient(90deg,#22D3EE,#A78BFA);-webkit-background-clip:text;background-clip:text;color:transparent">PILOT</span></div><div class="tag" style="margin-bottom:10px">Mission control</div>')
        scen = st.selectbox("Scenario", list(SCENARIOS), format_func=lambda k: SCENARIOS[k]["label"],
                            index=list(SCENARIOS).index(p["scen"]), key="ctl_scen")
        st.caption(SCENARIOS[scen]["desc"])
        c1, c2 = st.columns(2)
        c1.button("⏯ Run / Pause", on_click=cb_pause, **BW)
        c2.button("⏭ +15 min", on_click=cb_step, **BW)
        speed = st.select_slider("Simulation speed", options=[1, 2, 4], value=p["speed"], format_func=lambda v: f"{v}×", key="ctl_speed")
        st.caption("1× ≈ 7.5 simulated minutes per real second.")
        st.markdown("---")
        spike = st.slider("Spike severity (× TOU)", 1.5, 4.0, float(p["spike"]), 0.1, key="ctl_spike")
        cap = st.slider("Portfolio demand cap (kW)", 1200, 2400, int(p["cap"]), 25, key="ctl_cap")
        flex = st.slider("Flexible load share (%)", 10, 60, int(p["flex"]), 1, key="ctl_flex")
        batt = st.slider("Battery fleet scale (%)", 0, 150, int(p["batt"]), 5, key="ctl_batt")
        comfort = st.slider("Auto-approve comfort budget (±°C)", 0.5, 2.0, float(p["comfort"]), 0.1, key="ctl_comfort")
        st.markdown("---")
        auto = st.toggle("Autopilot · auto-approve within guardrails", value=p["autopilot"], key="ctl_auto")
        st.caption(f"Guardrails: comfort ±{comfort:.1f}°C · auto-impact ≤ $250 · hard cap {cap:,} kW. Anything beyond needs a human.")
        st.button("⚡ Inject price spike now", on_click=cb_spike, **BW)
        st.button("🛑 Trigger demand-response event", on_click=cb_dr, **BW)
        st.button("🔄 Reset simulation", on_click=cb_reset, **BW)
        st.caption("Demo tip: inject a spike, then approve the dispatch in 🤖 Agent Console. Sandbox twin — no live hardware is controlled.")
    new = dict(scen=scen, speed=speed, spike=spike, cap=cap, flex=flex, batt=batt, comfort=comfort, autopilot=auto)
    old = s["params"]
    if new["scen"] != old["scen"]:
        s["params"].update(new)
        for q in s["pending"]:
            add_log(s, "SYS", f"Proposal withdrawn · {q['title']}", "Scenario switched.", "", "INFO")
        s["pending"] = []; s["boost"] = []
        keep = min(s["idx"], N - 1)
        build_day(s, keep)
        add_log(s, "SYS", f"Scenario switched → {SCENARIOS[scen]['label']}", f"Day re-simulated to {fmt_t(keep)} under new physics.", "", "INFO")
        replan(s, "Scenario physics applied — full re-optimization.")
    elif any(new[k] != old[k] for k in ("spike", "cap", "flex", "batt")):
        s["params"].update(new)
        for e in s["events"]:
            if e["kind"] == "cpp" and e["src"] in ("forecast", "manual"):
                e["mult"] = None if e["src"] == "forecast" else spike
        oldp = s["plan"]["prices"].copy()
        s["plan"]["prices"] = build_prices(s["events"], spike, np.random.default_rng(1000 + s["day"]))
        s["plan"]["prices"][:s["idx"]] = oldp[:s["idx"]]
        s["plan"]["cap"] = build_cap(s["events"], cap)
        replan(s, "Scenario parameters updated — schedule re-optimized live.")
    else:
        s["params"].update(new)

# ---- main ----------------------------------------------------------------------------------
if "sim" not in st.session_state:
    st.session_state.sim = init_sim()

md(f"<style>{CSS}</style>")
md('<div class="mast"><div class="brand">'
   '<svg width="38" height="38" viewBox="0 0 40 40"><defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1">'
   '<stop offset="0" stop-color="#22D3EE"/><stop offset="1" stop-color="#A78BFA"/></linearGradient></defs>'
   '<polygon points="20,2 36,11 36,29 20,38 4,29 4,11" fill="none" stroke="url(#g1)" stroke-width="2.5"/>'
   '<path d="M22 8 L13 22 L19 22 L17 32 L27 17 L21 17 Z" fill="#A3E635"/></svg>'
   '<div><div class="wordmark">GRID<span>PILOT</span></div><div class="tag">Autonomous energy operations</div></div></div>'
   '<div class="mpills"><span class="mpill hot">3 FACILITIES · 148 METERS</span><span class="mpill">DIGITAL TWIN · SANDBOX</span>'
   '<span class="mpill">4 AGENTS · HUMAN-IN-LOOP</span><span class="mpill">v2.4</span></div></div>')
sidebar()
live_zone()
md('<div class="foot"><span>GRIDPILOT v2.4 · simulation sandbox — not connected to live assets</span>'
   '<span>TOU + CPP + OpenADR · MQTT / BACnet ready · every decision logged</span></div>')