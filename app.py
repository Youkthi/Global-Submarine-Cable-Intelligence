from pathlib import Path
import itertools

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import networkx as nx

# =====================================================
# PAGE CONFIGURATION
# =====================================================
st.set_page_config(
    page_title="Global Submarine Cable Intelligence",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = Path(__file__).parent / "data"
CURRENT_YEAR = pd.Timestamp.today().year

# =====================================================
# LIGHT BLUE / NAVY DASHBOARD THEME
# =====================================================
st.markdown("""
<style>
:root {
    --navy: #102F68;
    --blue: #087CCB;
    --cyan: #22A8E8;
    --pale: #EAF4FF;
    --border: #D5E8FA;
    --ink: #18345F;
}
.stApp {
    background: linear-gradient(180deg, #F5FAFF 0%, #EDF6FF 100%);
    color: var(--ink);
}
.block-container {
    max-width: 1600px;
    padding: 1.2rem 1.5rem 2.5rem;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #E5F2FF 0%, #F4F9FF 100%);
    border-right: 1px solid #CFE3F7;
}
h1, h2, h3 { color: var(--navy) !important; font-weight: 800 !important; }
h1 { font-size: 2.15rem !important; }
[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #C9DFF2 !important;
    border-radius: 16px !important;
    padding: 19px 21px !important;
    box-shadow: 0 5px 18px rgba(24, 75, 130, .09) !important;
    min-height: 122px !important;
    justify-content: center !important;
}
[data-testid="stMetricLabel"] {
    color: #496582 !important; font-size: 0.95rem !important;
    font-weight: 700 !important; white-space: normal !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
    color: #102F68 !important; font-size: 2.15rem !important;
    line-height: 1.15 !important; font-weight: 850 !important;
    white-space: normal !important; overflow: visible !important;
}
[data-testid="stMetricDelta"] { font-size: .82rem !important; }
[data-testid="stPlotlyChart"] {
    background: #FFFFFF !important;
    border: 1px solid var(--border) !important;
    border-radius: 14px !important;
    padding: 8px !important;
    min-width: 0 !important;
    overflow: visible !important;
    box-shadow: 0 3px 12px rgba(24, 75, 130, .045) !important;
}
[data-testid="stHorizontalBlock"] { gap: 1.25rem !important; }
[data-testid="stMarkdownContainer"] p { line-height: 1.55; }
[data-testid="stDataFrame"], [data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 12px;
}
.stButton > button {
    background: #087CCB; color: white; border: 0; border-radius: 8px;
}
.stCaption, [data-testid="stCaptionContainer"] { color: #607995; }
hr { border-color: #D5E8FA; }
.hero {
    background: linear-gradient(105deg, #FFFFFF 0%, #E8F5FF 55%, #B9E2FF 100%);
    border: 1px solid #CDE7FB;
    border-radius: 18px;
    padding: 20px 24px;
    margin-bottom: 15px;
    box-shadow: 0 5px 18px rgba(25, 91, 150, .07);
}
.hero-title {
    color: #102F68; font-size: 2.25rem; font-weight: 850;
    line-height: 1.15; margin: 0;
}
.hero-subtitle { color: #244C7B; font-size: 1rem; margin-top: 8px; }
.section-card {
    background: #FFFFFF; border: 1px solid #D5E8FA;
    border-radius: 15px; padding: 12px 14px;
}
.insight-panel {
    background: linear-gradient(120deg, #D9EEFF, #F1F8FF);
    border: 1px solid #C6E2FA; border-radius: 15px;
    padding: 20px 22px; min-height: 330px; height: auto; overflow: visible;
}
.insight-panel h3 { margin-top: 0; }
.small-note { color: #5B7591; font-size: .82rem; }
a { color: #087CCB !important; text-decoration: none; }
</style>
""", unsafe_allow_html=True)

# =====================================================
# LOAD DATA
# =====================================================
@st.cache_data
def load_data():
    cables = pd.read_csv(DATA_DIR / "cables.csv")
    routes = pd.read_csv(DATA_DIR / "cable_routes.csv")
    countries = pd.read_csv(DATA_DIR / "countries.csv")
    landing_points = pd.read_csv(DATA_DIR / "landing_points.csv")
    landing_geo = pd.read_csv(DATA_DIR / "landing_points_geo.csv")
    return cables, routes, countries, landing_points, landing_geo

try:
    cables, routes, countries, landing_points, landing_geo = load_data()
except FileNotFoundError as exc:
    st.error(f"Required data file not found: {exc}")
    st.info("Keep the five CSV files inside a folder named 'data' beside app.py.")
    st.stop()

required_cable_cols = {"id", "name"}
required_lp_cols = {"cable_id", "country"}
required_route_cols = {"cable_id", "longitude", "latitude"}
if not required_cable_cols.issubset(cables.columns):
    st.error(f"cables.csv must contain: {sorted(required_cable_cols)}")
    st.stop()
if not required_lp_cols.issubset(landing_points.columns):
    st.error(f"landing_points.csv must contain: {sorted(required_lp_cols)}")
    st.stop()
if not required_route_cols.issubset(routes.columns):
    st.error(f"cable_routes.csv must contain: {sorted(required_route_cols)}")
    st.stop()

cables["_id_key"] = cables["id"].astype(str)
routes["_id_key"] = routes["cable_id"].astype(str)
landing_points["_id_key"] = landing_points["cable_id"].astype(str)

# =====================================================
# SIDEBAR FILTERS AND NAVIGATION
# =====================================================
st.sidebar.markdown("## 🌐 Cable Intelligence")
st.sidebar.caption("Explore global infrastructure")
st.sidebar.markdown("---")
st.sidebar.markdown("**Dashboard sections**")
st.sidebar.markdown(
    '<div style="line-height:2.0">'
    '<a href="#global-overview">⌂ &nbsp; Overview</a><br>'
    '<a href="#global-network-map">⌘ &nbsp; Network Analysis</a><br>'
    '<a href="#network-resilience">⬡ &nbsp; Resilience & Reliability</a><br>'
    '<a href="#ownership-suppliers">▦ &nbsp; Ownership & Suppliers</a><br>'
    '<a href="#cable-deployment">▦ &nbsp; Cable Age & Future Plans</a><br>'
    '<a href="#key-insights">● &nbsp; Key Insights</a><br>'
    '<a href="#cable-explorer">⌕ &nbsp; Cable Explorer</a><br>'
    '<a href="#outage-simulator">⚠ &nbsp; Outage Simulator</a><br>'
    '<a href="#methodology-validation">▤ &nbsp; Methodology & Validation</a>'
    '</div>',
    unsafe_allow_html=True,
)
st.sidebar.markdown("---")
status_options = sorted(cables["status"].dropna().astype(str).unique()) if "status" in cables else []
selected_status = st.sidebar.multiselect(
    "Filter cable status", status_options, default=status_options
)
country_options = sorted(landing_points["country"].dropna().astype(str).unique())
selected_country = st.sidebar.selectbox(
    "Filter landing country", ["All countries"] + country_options
)

filtered_cables = cables.copy()
if "status" in filtered_cables.columns:
    filtered_cables = filtered_cables[
        filtered_cables["status"].astype(str).isin(selected_status)
    ]
if selected_country != "All countries":
    country_ids = landing_points.loc[
        landing_points["country"].astype(str) == selected_country, "_id_key"
    ].unique()
    filtered_cables = filtered_cables[filtered_cables["_id_key"].isin(country_ids)]

# =====================================================
# HEADER
# =====================================================
st.markdown("""
<div class="hero">
  <div style="display:flex; align-items:center; gap:18px; flex-wrap:wrap">
    <div style="font-size:3.6rem; line-height:1">🌐</div>
    <div style="flex:1; min-width:260px">
      <div class="hero-title">Global Submarine Cable Intelligence</div>
      <div class="hero-subtitle">Mapping • Analyzing • Understanding the Undersea Network</div>
    </div>
    <div style="font-size:3.2rem">🌊 🚢</div>
  </div>
</div>
""", unsafe_allow_html=True)

# =====================================================
# FOUR KPI CARDS
# =====================================================
st.markdown('<div id="global-overview"></div>', unsafe_allow_html=True)
k1, k2, k3, k4 = st.columns(4)
k1.metric("🌐 Cables", f"{len(cables):,}")
country_total = countries["country"].nunique() if "country" in countries else landing_points["country"].nunique()
k2.metric("Countries", f"{country_total:,}")
k3.metric("Landing Points", f"{len(landing_points):,}")
k4.metric("Route Points", f"{len(routes):,}")
st.caption("Dataset totals are shown above; sidebar filters apply to the detailed explorer below.")

# =====================================================
# PREPARE COUNTRY GRAPH AND CENTRALITY
# =====================================================
valid_links = landing_points.dropna(subset=["country", "_id_key"]).copy()
valid_links["country"] = valid_links["country"].astype(str).str.strip()
valid_links = valid_links[valid_links["country"] != ""]
all_countries = sorted(valid_links["country"].unique())

cable_country_groups = (
    valid_links.groupby("_id_key")["country"]
    .apply(lambda values: sorted(set(values)))
    .to_dict()
)

G = nx.Graph()
G.add_nodes_from(all_countries)
for country_list in cable_country_groups.values():
    for country_a, country_b in itertools.combinations(country_list, 2):
        if country_a != country_b:
            G.add_edge(country_a, country_b)

degree = nx.degree_centrality(G) if G.number_of_nodes() > 1 else {}
betweenness = nx.betweenness_centrality(G) if G.number_of_nodes() > 1 else {}
centrality_df = pd.DataFrame({
    "Country": list(degree.keys()),
    "Degree Centrality": list(degree.values()),
    "Betweenness Centrality": [betweenness[c] for c in degree],
})
if not centrality_df.empty:
    centrality_df = centrality_df.sort_values("Degree Centrality", ascending=False)

# Prepare landing-point locations by joining landing_points.csv to landing_points_geo.csv.
# The supplied IDs match exactly, so every landing-point record can be mapped.
landing_geo_clean = landing_geo.copy()
landing_geo_clean["latitude"] = pd.to_numeric(landing_geo_clean["latitude"], errors="coerce")
landing_geo_clean["longitude"] = pd.to_numeric(landing_geo_clean["longitude"], errors="coerce")
landing_geo_clean = landing_geo_clean.dropna(subset=["id", "latitude", "longitude"])
landing_geo_clean = landing_geo_clean[
    landing_geo_clean["latitude"].between(-90, 90)
    & landing_geo_clean["longitude"].between(-180, 180)
]
landing_point_counts = (
    landing_points.dropna(subset=["landing_point_id"])
    .groupby("landing_point_id")
    .agg(
        cable_count=("_id_key", "nunique"),
        country=("country", lambda values: ", ".join(sorted(set(values.dropna().astype(str))))),
    )
    .reset_index()
)
landing_map = landing_geo_clean.merge(
    landing_point_counts, left_on="id", right_on="landing_point_id", how="left"
)
landing_map["cable_count"] = landing_map["cable_count"].fillna(0).astype(int)

# =====================================================
# ROW 1: GLOBAL CABLE MAP + CENTRALITY
# =====================================================
st.markdown('<div id="global-network-map"></div>', unsafe_allow_html=True)
st.markdown("## 🗺️ Global Submarine Cable Network")
st.markdown("### Interactive Earth View")
map_routes = routes.dropna(subset=["longitude", "latitude"]).copy()
map_routes["longitude"] = pd.to_numeric(map_routes["longitude"], errors="coerce")
map_routes["latitude"] = pd.to_numeric(map_routes["latitude"], errors="coerce")
map_routes = map_routes.dropna(subset=["longitude", "latitude"])
if not map_routes.empty:
    sort_cols = [c for c in ["_id_key", "segment_id", "point_order"] if c in map_routes.columns]
    if sort_cols:
        map_routes = map_routes.sort_values(sort_cols)
    map_lons, map_lats = [], []
    group_cols = [c for c in ["_id_key", "segment_id"] if c in map_routes.columns]
    grouped = map_routes.groupby(group_cols, sort=False) if group_cols else [(None, map_routes)]
    for _, part in grouped:
        map_lons.extend(part["longitude"].tolist() + [None])
        map_lats.extend(part["latitude"].tolist() + [None])
    world_map = go.Figure()
    world_map.add_trace(go.Scattergeo(
        lon=map_lons, lat=map_lats, mode="lines",
        line=dict(width=1.15, color="#08A9E8"),
        hoverinfo="skip", name="Submarine cable routes", opacity=0.82
    ))
    if not landing_map.empty:
        world_map.add_trace(go.Scattergeo(
            lon=landing_map["longitude"],
            lat=landing_map["latitude"],
            mode="markers",
            name="Landing points",
            text=landing_map["name"],
            customdata=landing_map[["country", "cable_count"]],
            marker=dict(
                size=5,
                color="#FFD166",
                opacity=0.92,
                line=dict(width=0.65, color="#102F68"),
            ),
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Country: %{customdata[0]}<br>"
                "Connected cable records: %{customdata[1]}"
                "<extra></extra>"
            ),
        ))
    world_map.update_geos(
        projection_type="orthographic",
        projection_rotation=dict(lon=-25, lat=15, roll=0),
        projection_scale=1.02,
        showland=True, landcolor="#DCE6EF",
        showcountries=True, countrycolor="#AABBCB", countrywidth=0.55,
        showocean=True, oceancolor="#0B2B50",
        showlakes=True, lakecolor="#17446D",
        showcoastlines=True, coastlinecolor="#F1F7FC", coastlinewidth=0.8,
        showframe=True, framecolor="#A8C7E0", bgcolor="white",
    )
    world_map.update_layout(
        template="plotly_white", height=650,
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial", color="#18345F"),
    )
    st.plotly_chart(world_map, width="stretch", config={"displayModeBar": True, "displaylogo": False})
    st.caption(
        f"Global route view: {len(map_routes):,} route-coordinate records and "
        f"{len(landing_map):,} geocoded landing-point locations. "
        "Hover over gold markers for landing-point details; rotate and zoom to explore."
    )
else:
    st.warning("No usable route coordinates were found.")

# CENTRALITY — give both charts enough room for country labels and values
st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
st.markdown("## 📊 Network Centrality Analysis")
if not centrality_df.empty:
    centrality_left, centrality_right = st.columns(2, gap="large")
    with centrality_left:
        st.markdown("### Top Countries — Degree Centrality")
        degree_plot = centrality_df.nlargest(10, "Degree Centrality").sort_values("Degree Centrality")
        fig_degree = px.bar(
            degree_plot, x="Degree Centrality", y="Country", orientation="h",
            text=degree_plot["Degree Centrality"].map(lambda v: f"{v:.3f}"),
            color_discrete_sequence=["#168FE5"], template="plotly_white",
        )
        fig_degree.update_traces(textposition="outside", cliponaxis=False)
        fig_degree.update_layout(height=470, margin=dict(l=115, r=65, t=25, b=55),
                                 yaxis_title=None, xaxis_title="Degree centrality",
                                 uniformtext_minsize=10, uniformtext_mode="hide")
        st.plotly_chart(fig_degree, width="stretch", config={"displayModeBar": False})
    with centrality_right:
        st.markdown("### Top Countries — Betweenness Centrality")
        between_plot = centrality_df.nlargest(10, "Betweenness Centrality").sort_values("Betweenness Centrality")
        fig_between = px.bar(
            between_plot, x="Betweenness Centrality", y="Country", orientation="h",
            text=between_plot["Betweenness Centrality"].map(lambda v: f"{v:.3f}"),
            color_discrete_sequence=["#20A6C2"], template="plotly_white",
        )
        fig_between.update_traces(textposition="outside", cliponaxis=False)
        fig_between.update_layout(height=470, margin=dict(l=115, r=65, t=25, b=55),
                                  yaxis_title=None, xaxis_title="Betweenness centrality",
                                  uniformtext_minsize=10, uniformtext_mode="hide")
        st.plotly_chart(fig_between, width="stretch", config={"displayModeBar": False})
else:
    st.info("There are not enough connected countries to calculate centrality.")

# =====================================================
# ROW 2: RESILIENCE + OWNERSHIP / SUPPLIERS
# =====================================================
st.markdown('<div id="network-resilience"></div>', unsafe_allow_html=True)
st.markdown('<div id="ownership-suppliers"></div>', unsafe_allow_html=True)
st.markdown("## 🛡️ Network Resilience & Cable Ownership")
res_col, own_col = st.columns([1.05, 1.25], gap="medium")

components = list(nx.connected_components(G)) if G.number_of_nodes() else []
largest_component = max(components, key=len) if components else set()
coverage = (len(largest_component) / G.number_of_nodes() * 100) if G.number_of_nodes() else 0.0

with res_col:
    st.markdown("### Network Resilience Score")
    st.metric("Structural Connectivity Coverage", f"{coverage:.1f}%")
    gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=coverage,
        number={"suffix": "%", "font": {"size": 34, "color": "#102F68"}},
        title={"text": "Largest connected component coverage"},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "#55708F"},
            "bar": {"color": "#168FE5"},
            "bgcolor": "#E5F2FC",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 50], "color": "#FCE8E8"},
                {"range": [50, 80], "color": "#FFF3D6"},
                {"range": [80, 100], "color": "#DDF3E8"},
            ],
        },
    ))
    gauge.update_layout(height=235, margin=dict(l=15, r=15, t=45, b=5), paper_bgcolor="white")
    st.plotly_chart(gauge, width="stretch", config={"displayModeBar": False})
    r1, r2 = st.columns(2)
    r1.metric("Countries in Network", f"{G.number_of_nodes():,}")
    r2.metric("Country-to-Country Links", f"{G.number_of_edges():,}")
    st.caption("This is a structural connectivity proxy based on shared cable landing countries—not real traffic capacity or measured internet availability.")

with own_col:
    st.markdown("### Cable Ownership & Supplier Analysis")
    if {"owners", "suppliers"}.issubset(cables.columns):
        ownership_data = cables[["name", "owners", "suppliers"]].copy()
        owner_counts = ownership_data.assign(
            owners=ownership_data["owners"].fillna("").astype(str).str.split(",")
        ).explode("owners")
        owner_counts["owners"] = owner_counts["owners"].str.strip()
        supplier_counts = ownership_data.assign(
            suppliers=ownership_data["suppliers"].fillna("").astype(str).str.split(",")
        ).explode("suppliers")
        supplier_counts["suppliers"] = supplier_counts["suppliers"].str.strip()
        owner_counts = owner_counts[owner_counts["owners"].ne("")]
        supplier_counts = supplier_counts[supplier_counts["suppliers"].ne("")]
        oa, sa = st.columns(2)
        with oa:
            st.markdown("**Top Cable Owners**")
            top_owners = owner_counts["owners"].value_counts().head(8).sort_values().rename_axis("Owner").reset_index(name="Cable Count")
            if not top_owners.empty:
                fig_owner = px.bar(top_owners, x="Cable Count", y="Owner", orientation="h", color_discrete_sequence=["#5B55B8"], template="plotly_white")
                fig_owner.update_layout(height=390, margin=dict(l=145, r=35, t=15, b=45), yaxis_title=None, xaxis_title="Cable records")
                st.plotly_chart(fig_owner, width="stretch", config={"displayModeBar": False})
        with sa:
            st.markdown("**Top Cable Suppliers**")
            top_suppliers = supplier_counts["suppliers"].value_counts().head(8).sort_values().rename_axis("Supplier").reset_index(name="Cable Count")
            if not top_suppliers.empty:
                fig_supplier = px.bar(top_suppliers, x="Cable Count", y="Supplier", orientation="h", color_discrete_sequence=["#20A6C2"], template="plotly_white")
                fig_supplier.update_layout(height=390, margin=dict(l=145, r=35, t=15, b=45), yaxis_title=None, xaxis_title="Cable records")
                st.plotly_chart(fig_supplier, width="stretch", config={"displayModeBar": False})
        st.caption("Owner and supplier names are separated using commas as represented in the source fields. Names that themselves contain commas may be split imperfectly; interpret these charts as indicative counts rather than a fully normalised organisation registry. Joint ownership and multi-supplier records can make combined counts exceed the number of cable systems.")
    else:
        st.info("The owners and suppliers columns are not both available in cables.csv.")

# =====================================================
# ROW 3: DEDICATED FULL-WIDTH CABLE DEPLOYMENT TREND
# =====================================================
st.markdown('<div id="cable-deployment"></div>', unsafe_allow_html=True)
st.markdown("## 📅 Cable Deployment Trends")
st.caption("A dedicated full-width view of submarine cable deployment by ready-for-service year.")
if "rfs_year" in cables.columns:
    year_data = cables.copy()
    year_data["rfs_year"] = pd.to_numeric(year_data["rfs_year"], errors="coerce")
    year_data = year_data.dropna(subset=["rfs_year"])
    year_data = year_data[(year_data["rfs_year"] >= 1950) & (year_data["rfs_year"] <= CURRENT_YEAR + 15)]
    if not year_data.empty:
        year_counts = year_data.groupby("rfs_year").size().reset_index(name="Cable Count")
        fig_years = px.area(
            year_counts, x="rfs_year", y="Cable Count",
            template="plotly_white",
            color_discrete_sequence=["#168FE5"],
            labels={"rfs_year": "Ready-for-Service Year", "Cable Count": "Number of cables"},
            hover_data={"rfs_year": ":.0f", "Cable Count": True},
        )
        fig_years.update_traces(
            line=dict(color="#102F68", width=3),
            fillcolor="rgba(22,143,229,0.20)",
            mode="lines+markers",
            marker=dict(size=6, color="#168FE5"),
            hovertemplate="Year: %{x:.0f}<br>Cables: %{y:,}<extra></extra>",
        )
        fig_years.update_layout(
            height=720,
            autosize=True,
            margin=dict(l=85, r=45, t=35, b=90),
            xaxis_title="Ready-for-Service Year",
            yaxis_title="Number of Cable Systems",
            font=dict(size=14, color="#18345F"),
            title=dict(text="Global Submarine Cable Deployment by Year", x=0.02, xanchor="left", font=dict(size=20)),
            hovermode="x unified",
            showlegend=False,
        )
        fig_years.update_xaxes(showgrid=False, tickmode="linear", dtick=5, tickangle=0, automargin=True)
        fig_years.update_yaxes(showgrid=True, gridcolor="rgba(24,52,95,0.10)", rangemode="tozero", automargin=True)
        # Deliberately rendered outside all st.columns() blocks at full page width.
        st.plotly_chart(fig_years, width="stretch", config={"displayModeBar": True, "displaylogo": False, "responsive": True})
        planned_count = 0
        if "is_planned" in cables.columns:
            planned_count = cables["is_planned"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
        else:
            planned_count = (year_data["rfs_year"] > CURRENT_YEAR).sum()
        st.metric("Records marked / estimated as planned", f"{planned_count:,}")
    else:
        st.info("No valid RFS year values are available.")
else:
    st.info("The rfs_year column is not available.")

st.markdown('<div id="key-insights"></div>', unsafe_allow_html=True)
st.markdown("## 💡 Key Insights")
st.markdown("Explore the strongest connectivity hubs, network structure and deployment signals found in the supplied dataset.")

# Build insight cards from the actual dataset and calculated network model.
insight_cards = []
if not centrality_df.empty:
    degree_leader = centrality_df.nlargest(1, "Degree Centrality").iloc[0]
    insight_cards.append(("🌐", "Top connectivity hub", str(degree_leader["Country"]),
                          f"Highest degree centrality ({degree_leader['Degree Centrality']:.3f}) in the country network model."))
    between_leader = centrality_df.nlargest(1, "Betweenness Centrality").iloc[0]
    insight_cards.append(("🔗", "Key network bridge", str(between_leader["Country"]),
                          f"Highest betweenness centrality ({between_leader['Betweenness Centrality']:.3f}); this country sits on more shortest paths in the model."))

insight_cards.append(("🛡️", "Network connectivity", f"{coverage:.1f}%",
                      f"{len(largest_component):,} of {G.number_of_nodes():,} represented countries belong to the largest connected component."))

if "status" in cables.columns:
    status_counts = cables["status"].fillna("Unknown").astype(str).value_counts()
    if not status_counts.empty:
        insight_cards.append(("📡", "Most common cable status", str(status_counts.index[0]),
                              f"{int(status_counts.iloc[0]):,} cable records carry this status."))

if "is_planned" in cables.columns:
    planned_total = int(cables["is_planned"].astype(str).str.strip().str.lower().isin(["true", "1", "yes"]).sum())
    insight_cards.append(("🚀", "Planned infrastructure", f"{planned_total:,} records",
                          "Cable records explicitly marked as planned in the dataset."))

if "rfs_year" in cables.columns:
    insight_years = pd.to_numeric(cables["rfs_year"], errors="coerce").dropna()
    insight_years = insight_years[(insight_years >= 1950) & (insight_years <= CURRENT_YEAR + 15)]
    if not insight_years.empty:
        peak_year = int(insight_years.value_counts().idxmax())
        peak_count = int(insight_years.value_counts().max())
        insight_cards.append(("📈", "Peak deployment year", str(peak_year),
                              f"Highest number of recorded ready-for-service entries: {peak_count:,} cables."))

# Full-width responsive grid: three readable insight cards per row.
for row_start in range(0, len(insight_cards), 3):
    card_cols = st.columns(3, gap="large")
    for col, card in zip(card_cols, insight_cards[row_start:row_start + 3]):
        icon, heading, value, description = card
        with col:
            st.markdown(f"""
            <div style="background:linear-gradient(145deg,#FFFFFF 0%,#EFF7FF 100%);
                        border:1px solid #CFE3F5;border-radius:16px;padding:20px 20px 22px;
                        min-height:190px;box-shadow:0 5px 16px rgba(16,47,104,.06);">
              <div style="font-size:25px;margin-bottom:10px">{icon}</div>
              <div style="font-size:13px;font-weight:700;letter-spacing:.4px;text-transform:uppercase;color:#54708F;margin-bottom:8px">{heading}</div>
              <div style="font-size:25px;line-height:1.2;font-weight:800;color:#102F68;overflow-wrap:anywhere;margin-bottom:10px">{value}</div>
              <div style="font-size:13px;line-height:1.5;color:#45617F">{description}</div>
            </div>
            """, unsafe_allow_html=True)

st.caption("Interpretation note: centrality and connectivity insights are calculated from the simplified country-sharing-cable graph. They do not measure internet traffic, bandwidth or real-world service availability.")

# =====================================================
# EXISTING DETAILED TOOLS (KEPT, COLLAPSED TO KEEP THE
# MAIN DASHBOARD CLOSE TO THE REQUESTED REFERENCE IMAGE)
# =====================================================
st.divider()
st.markdown('<div id="cable-explorer"></div>', unsafe_allow_html=True)
st.markdown("## 🔎 Cable Explorer & Selected Cable Route")
with st.expander("Open cable inventory and route details", expanded=True):
    st.markdown("### Explore the global cable inventory")
    st.caption("Search the filtered cable inventory, select a system, and inspect its deployment details, landing points and mapped route.")

    search_col, count_col = st.columns([4, 1])
    with search_col:
        cable_search = st.text_input("Search by cable name, owner or supplier", placeholder="Type a cable, company or supplier name...", key="cable_explorer_search")
    explorer_data = filtered_cables.copy()
    if cable_search.strip():
        search_mask = pd.Series(False, index=explorer_data.index)
        for search_column in ["name", "owners", "suppliers"]:
            if search_column in explorer_data.columns:
                search_mask |= explorer_data[search_column].fillna("").astype(str).str.contains(cable_search.strip(), case=False, regex=False)
        explorer_data = explorer_data[search_mask]
    with count_col:
        st.metric("Matching cables", f"{len(explorer_data):,}")

    if explorer_data.empty:
        st.warning("No cables match the current filters and search. Try a different keyword or adjust the sidebar filters.")
    else:
        display_columns = [c for c in ["name", "status", "rfs_year", "length_km", "owners", "suppliers", "landing_point_count"] if c in explorer_data.columns]
        table_data = explorer_data[display_columns].sort_values("name", na_position="last").copy()
        if "length_km" in table_data.columns:
            table_data["length_km"] = pd.to_numeric(table_data["length_km"], errors="coerce").map(lambda v: f"{v:,.0f} km" if pd.notna(v) else "—")
        st.dataframe(table_data, width="stretch", hide_index=True, height=330)

        labels = explorer_data[["_id_key", "name"]].drop_duplicates().copy()
        labels["label"] = labels["name"].fillna("Unnamed cable").astype(str) + " (ID " + labels["_id_key"].astype(str) + ")"
        selected_label = st.selectbox("Select a cable system for detailed inspection", labels["label"].tolist(), key="cable_detail_selector")
        selected_id = labels.loc[labels["label"] == selected_label, "_id_key"].iloc[0]
        selected_cable = cables[cables["_id_key"] == selected_id].iloc[0]

        st.markdown("---")
        st.markdown(f"### {selected_cable.get('name', 'Selected cable system')}")
        cable_length = pd.to_numeric(pd.Series([selected_cable.get("length_km")]), errors="coerce").iloc[0]
        landing_count = selected_cable.get("landing_point_count", "—")
        detail_cols = st.columns(4)
        detail_cols[0].metric("Operational status", str(selected_cable.get("status", "Unknown")))
        detail_cols[1].metric("Ready-for-service year", str(selected_cable.get("rfs_year", "—")))
        detail_cols[2].metric("Total cable length", f"{cable_length:,.0f} km" if pd.notna(cable_length) else "—")
        detail_cols[3].metric("Landing points", f"{int(landing_count):,}" if pd.notna(pd.to_numeric(pd.Series([landing_count]), errors="coerce").iloc[0]) else "—")

        info_left, info_right = st.columns(2)
        with info_left:
            st.markdown("**Ownership**")
            st.write(str(selected_cable.get("owners", "Not available")) if pd.notna(selected_cable.get("owners")) else "Not available")
        with info_right:
            st.markdown("**Suppliers**")
            st.write(str(selected_cable.get("suppliers", "Not available")) if pd.notna(selected_cable.get("suppliers")) else "Not available")

        selected_lps = landing_points[landing_points["_id_key"] == selected_id]
        selected_route = routes[routes["_id_key"] == selected_id].dropna(subset=["longitude", "latitude"]).copy()
        lp_col, route_col = st.columns([1, 2])
        with lp_col:
            st.markdown("**Landing-point locations**")
            if not selected_lps.empty:
                lp_columns = [c for c in ["landing_point_name", "country"] if c in selected_lps.columns]
                st.dataframe(selected_lps[lp_columns].drop_duplicates(), width="stretch", hide_index=True, height=390)
            else:
                st.info("No landing-point records are available for this cable in the dataset.")
        with route_col:
            st.markdown("**Cable route map**")
            if not selected_route.empty:
                sort_cols = [c for c in ["segment_id", "point_order"] if c in selected_route.columns]
                if sort_cols:
                    selected_route = selected_route.sort_values(sort_cols)
                fig_route = px.line_geo(
                    selected_route,
                    lat="latitude",
                    lon="longitude",
                    color="segment_id" if "segment_id" in selected_route.columns else None,
                    projection="natural earth",
                    template="plotly_white",
                )
                fig_route.update_geos(
                    showland=True, landcolor="#E8EEF5", showcountries=True,
                    countrycolor="#C4D2E0", showocean=True, oceancolor="#E7F4FF",
                    showcoastlines=True, coastlinecolor="#A9B9C9",
                )
                selected_geo = selected_lps.merge(
                    landing_geo_clean[["id", "latitude", "longitude", "name"]],
                    left_on="landing_point_id", right_on="id", how="inner",
                )
                if not selected_geo.empty:
                    fig_route.add_trace(go.Scattergeo(
                        lat=selected_geo["latitude"],
                        lon=selected_geo["longitude"],
                        mode="markers",
                        name="Landing points",
                        text=selected_geo["landing_point_name"],
                        marker=dict(size=9, color="#E6A700", line=dict(width=1, color="#17365D")),
                        hovertemplate="<b>%{text}</b><extra>Landing point</extra>",
                    ))
                fig_route.update_layout(
                    height=520,
                    margin=dict(l=8, r=8, t=12, b=8),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    legend_title_text="Route segment",
                )
                st.plotly_chart(fig_route, width="stretch", config={"displayModeBar": True, "scrollZoom": True})
            else:
                st.info("Route coordinates are not available for this cable in the dataset.")

st.markdown('<div id="outage-simulator"></div>', unsafe_allow_html=True)
st.markdown("## 🚨 Cable Outage Simulator")
st.markdown("Explore how removing one submarine cable changes the simplified global country-connectivity network.")

outage_options = cables[["_id_key", "name"]].drop_duplicates().copy()
outage_options["label"] = outage_options["name"].fillna("Unnamed cable").astype(str) + " (ID " + outage_options["_id_key"] + ")"
outage_label = st.selectbox("Select a cable to simulate an outage", outage_options["label"].tolist(), key="outage_selector")
outage_id = outage_options.loc[outage_options["label"] == outage_label, "_id_key"].iloc[0]
selected_outage_name = outage_options.loc[outage_options["_id_key"] == outage_id, "name"].iloc[0]


def network_components(failed_cable=None):
    graph = nx.Graph()
    graph.add_nodes_from(all_countries)
    for cable_key, country_list in cable_country_groups.items():
        if cable_key == failed_cable:
            continue
        for country_a, country_b in itertools.combinations(country_list, 2):
            if country_a != country_b:
                graph.add_edge(country_a, country_b)
    return list(nx.connected_components(graph))

before_components = network_components()
after_components = network_components(failed_cable=outage_id)
before_isolated = {next(iter(c)) for c in before_components if len(c) == 1}
after_isolated = {next(iter(c)) for c in after_components if len(c) == 1}
newly_isolated = sorted(after_isolated - before_isolated)
impacted_countries = sorted(valid_links.loc[valid_links["_id_key"] == outage_id, "country"].dropna().astype(str).unique())
before_largest = max((len(c) for c in before_components), default=0)
after_largest = max((len(c) for c in after_components), default=0)

st.info(f"**Scenario:** Simulated removal of **{selected_outage_name}**. Results below show structural connectivity changes, not real-time service disruption.")
q1, q2, q3, q4 = st.columns(4)
q1.metric("Countries on selected cable", f"{len(impacted_countries):,}")
q2.metric("Network groups before", f"{len(before_components):,}")
q3.metric("Network groups after", f"{len(after_components):,}", delta=f"{len(after_components) - len(before_components):+}")
q4.metric("Newly isolated countries", f"{len(newly_isolated):,}")

chart_col, insight_col = st.columns([1.55, 1])
with chart_col:
    st.markdown("### Network fragmentation comparison")
    outage_comparison = pd.DataFrame({
        "Scenario": ["Before outage", "After outage"],
        "Connected groups": [len(before_components), len(after_components)],
        "Countries in largest group": [before_largest, after_largest],
    })
    fig_outage = px.bar(
        outage_comparison.melt(id_vars="Scenario", var_name="Measure", value_name="Countries / groups"),
        x="Scenario", y="Countries / groups", color="Measure", barmode="group",
        template="plotly_white", text_auto=True,
        color_discrete_sequence=["#1D4E89", "#16A6B6"],
    )
    fig_outage.update_layout(height=430, margin=dict(l=12, r=12, t=24, b=12),
                             legend_title_text="", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_outage, width="stretch", config={"displayModeBar": False})
with insight_col:
    st.markdown("### Scenario impact")
    st.metric("Largest connected group", f"{before_largest:,} → {after_largest:,}",
              delta=f"{after_largest - before_largest:+,} countries")
    if newly_isolated:
        st.warning("**Newly isolated in this model**\n\n" + ", ".join(newly_isolated))
    else:
        st.success("No additional countries become isolated in this simplified model.")
    st.markdown("**Countries associated with this cable**")
    st.write(", ".join(impacted_countries) if impacted_countries else "No landing-point country records are available.")

with st.expander("View connected country groups after simulated outage"):
    for index, component in enumerate(sorted(after_components, key=len, reverse=True), start=1):
        st.write(f"**Group {index} — {len(component)} countries:** " + ", ".join(sorted(component)))

st.markdown('<div id="methodology-validation"></div>', unsafe_allow_html=True)
with st.expander("📚 Methodology, Data Validation & Limitations", expanded=False):
    st.markdown("### Dataset integrity checks")
    v_cable_ids = set(cables["_id_key"].dropna())
    v_route_ids = set(routes["_id_key"].dropna())
    v_lp_ids = set(landing_points["_id_key"].dropna())
    route_lon = pd.to_numeric(routes["longitude"], errors="coerce")
    route_lat = pd.to_numeric(routes["latitude"], errors="coerce")
    valid_coordinate_mask = route_lon.between(-180, 180) & route_lat.between(-90, 90)
    duplicate_cable_ids = int(cables["_id_key"].duplicated().sum())
    missing_landing_countries = int(landing_points["country"].isna().sum())
    invalid_route_coordinates = int((~valid_coordinate_mask).sum())
    geo_lon = pd.to_numeric(landing_geo["longitude"], errors="coerce")
    geo_lat = pd.to_numeric(landing_geo["latitude"], errors="coerce")
    valid_geo_mask = geo_lon.between(-180, 180) & geo_lat.between(-90, 90)
    invalid_geo_coordinates = int((~valid_geo_mask).sum())
    lp_geo_id_matches = int(landing_points["landing_point_id"].isin(landing_geo["id"]).sum())
    validation_rows = [
        ("Cable records", f"{len(cables):,}", "Source inventory size"),
        ("Unique cable IDs", f"{len(v_cable_ids):,}", "Distinct cable identifiers"),
        ("Duplicate cable ID rows", f"{duplicate_cable_ids:,}", "Rows sharing a cable ID"),
        ("Cables represented in route data", f"{len(v_cable_ids & v_route_ids):,}", "Cable IDs found in both files"),
        ("Cables represented in landing-point data", f"{len(v_cable_ids & v_lp_ids):,}", "Cable IDs found in both files"),
        ("Route IDs absent from cable inventory", f"{len(v_route_ids - v_cable_ids):,}", "Potential unmatched route records"),
        ("Invalid or missing route coordinates", f"{invalid_route_coordinates:,}", "Coordinates outside valid longitude/latitude ranges or not numeric"),
        ("Landing points missing country", f"{missing_landing_countries:,}", "Rows without a country value"),
        ("Landing-point IDs matched to geospatial file", f"{lp_geo_id_matches:,} / {len(landing_points):,}", "Landing-point records whose IDs exist in landing_points_geo.csv"),
        ("Invalid landing-point coordinates", f"{invalid_geo_coordinates:,}", "Geospatial landing-point coordinates outside valid ranges or not numeric"),
    ]
    validation_df = pd.DataFrame(validation_rows, columns=["Validation check", "Result", "Description"])
    st.dataframe(validation_df, width="stretch", hide_index=True, height=340)
    a1, a2, a3 = st.columns(3)
    a1.metric("Cables with route data", f"{len(v_cable_ids & v_route_ids):,}")
    a2.metric("Cables with landing points", f"{len(v_cable_ids & v_lp_ids):,}")
    a3.metric("Unique represented countries", f"{len(all_countries):,}")

    st.markdown("### Analytical methodology")
    st.markdown("""
    - **Data integration:** Cable inventory, route-coordinate, country, landing-point and geospatial landing-point CSV files are loaded from the local `data` folder. Cable IDs link the records across files; landing-point IDs join the landing-point inventory to its latitude/longitude coordinates.
    - **Country network:** Each country listed for a cable is connected to every other country listed for that same cable. This creates an undirected, unweighted country graph.
    - **Degree centrality:** Indicates how many distinct country connections a country has relative to the possible connections in this graph.
    - **Betweenness centrality:** Indicates how frequently a country lies on shortest paths between other country pairs in the simplified graph.
    - **Resilience proxy:** Calculated as the share of represented countries inside the largest connected component.
    - **Outage scenario:** Removes the selected cable's country-to-country links and recalculates connected components. It is a what-if structural experiment, not a live outage report.
    - **Deployment trend:** Counts cable records by their ready-for-service (`rfs_year`) value. Planned records and future dates depend on how the source dataset encodes them.
    - **Landing-point map:** Joins landing-point IDs to the geospatial lookup file and displays the supplied coordinates; marker hover details show the recorded country and number of associated cable records.
    """)
    st.markdown("### Interpretation and limitations")
    st.warning("This dashboard is an exploratory analysis of the supplied dataset. The country graph treats every cable equally and does not model route capacity, bandwidth, traffic demand, latency, redundancy within a cable, ownership influence, repair times, physical damage, or real-time operational status. Owner/supplier name parsing is limited by the comma-separated source text. Therefore, centrality, resilience and outage outputs are structural indicators—not predictions of internet availability or actual service disruption.")
    st.caption("Validation checks describe the local CSV records at runtime. A non-zero count indicates records requiring review; it does not automatically mean the source data is incorrect." )

st.caption("GLOBAL SUBMARINE CABLE INTELLIGENCE | Interactive Infrastructure Analysis Project")
