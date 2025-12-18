import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px

st.set_page_config(page_title="Poverty & Millionaire Analytics", layout="wide")

st.title("Poverty & Millionaire Analytics Dashboard")
st.write("Upload the **povertymillionaires.xlsx** file to begin.")

# -----------------------------
# Helper: load + clean dataset
# -----------------------------
@st.cache_data
def load_data(uploaded_file) -> pd.DataFrame:
    df = pd.read_excel(uploaded_file)

    # Standardize column names (dataset has a typo: 'State Popiulation')
    df.columns = [c.strip() for c in df.columns]

    # Try to locate population column robustly
    pop_col = None
    for c in df.columns:
        if "pop" in c.lower():
            pop_col = c
            break

    # Expected columns
    required = {"State", "Number in Poverty", "Number of Millionaires"}
    if not required.issubset(set(df.columns)) or pop_col is None:
        st.error(
            "Dataset columns not recognized. Expected: State, Number in Poverty, "
            "Number of Millionaires, and a Population column."
        )
        st.stop()

    # Rename population to a clean name
    df = df.rename(columns={pop_col: "State Population"})

    # Ensure numeric
    for col in ["Number in Poverty", "Number of Millionaires", "State Population"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["State", "Number in Poverty", "Number of Millionaires", "State Population"])
    df["State"] = df["State"].astype(str).str.strip()

    # Calculated fields for Q2/Q3
    df["Millionaire Density"] = df["Number of Millionaires"] / df["State Population"]
    df["Poverty Rate"] = df["Number in Poverty"] / df["State Population"]

    return df


uploaded = st.file_uploader("Upload povertymillionaires.xlsx", type=["xlsx"])

if not uploaded:
    st.info("Waiting for file upload...")
    st.stop()

df = load_data(uploaded)

tab1, tab2, tab3 = st.tabs(["Poverty vs Millionaires", "Millionaire Density Map", "Poverty Rate"])

# -----------------------------
# TAB 1 (Q1): side-by-side bars
# -----------------------------
with tab1:
    st.header("Q1: Poverty vs Millionaire Population Across States")

    all_states = sorted(df["State"].unique().tolist())
    default_states = all_states[:5] if len(all_states) >= 5 else all_states

    selected_states = st.multiselect(
        "Select at least 5 states:",
        options=all_states,
        default=default_states
    )

    if len(selected_states) < 5:
        st.warning("Please select at least 5 states to meet the requirement.")
        st.stop()

    d1 = df[df["State"].isin(selected_states)].copy()

    # Matplotlib side-by-side bar chart
    x = np.arange(len(d1))
    width = 0.4

    fig, ax = plt.subplots()
    ax.bar(x - width/2, d1["Number in Poverty"], width, label="Number in Poverty")
    ax.bar(x + width/2, d1["Number of Millionaires"], width, label="Number of Millionaires")

    ax.set_xticks(x)
    ax.set_xticklabels(d1["State"])
    ax.set_xlabel("State")
    ax.set_ylabel("Population Count")
    ax.set_title("Poverty vs Millionaires (Selected States)")
    ax.legend()

    st.pyplot(fig)

    st.subheader("Brief Interpretation")
    st.write(
        "In the selected states, the poverty and millionaire counts differ a lot from state to state. "
        "Some states show high millionaire totals alongside high poverty totals, which can suggest large "
        "population size and unequal wealth distribution at the same time. Other states may have lower values "
        "for both groups, which may reflect smaller overall populations. Overall, this comparison shows that "
        "wealth concentration and poverty burden can exist together depending on the state."
    )

# -----------------------------
# TAB 2 (Q2): choropleth density
# -----------------------------
with tab2:
    st.header("Q2: Geographic Map of Millionaire Density by U.S. State")

    st.write("Millionaire Density = Number of Millionaires ÷ State Population")

    d2 = df.copy()

    fig_map = px.choropleth(
        d2,
        locations="State",          # expects state abbreviations like CA, NY, etc.
        locationmode="USA-states",
        color="Millionaire Density",
        scope="usa",
        hover_name="State",
        hover_data={
            "State Population": True,
            "Number of Millionaires": True,
            "Millionaire Density": ":.4f",
            "Number in Poverty": True
        },
        title="Millionaire Density by State (Millionaires / Population)"
    )

    st.plotly_chart(fig_map, use_container_width=True)

    st.subheader("Brief Interpretation (4–6 sentences)")
    st.write(
        "The map shows clear differences in millionaire density across U.S. states. "
        "States with higher density indicate a larger share of residents who are millionaires, "
        "which may relate to higher incomes, large financial sectors, or concentrated high-value industries. "
        "Lower-density states may have fewer high-wealth households relative to their total population. "
        "Regional patterns can appear where neighboring states share similar economic conditions. "
        "Overall, the map helps visualize where wealth is more concentrated compared to the rest of the country."
    )

# -----------------------------
# TAB 3 (Q3): poverty rate ranking
# -----------------------------
with tab3:
    st.header("Q3: Compare Poverty Rate Across States")

    d3 = df.copy()
    d3["Poverty Rate %"] = d3["Poverty Rate"] * 100
    d3 = d3.sort_values("Poverty Rate %", ascending=False)

    fig2, ax2 = plt.subplots(figsize=(8, 12))
    ax2.barh(d3["State"], d3["Poverty Rate %"])
    ax2.invert_yaxis()

    ax2.set_xlabel("Poverty Rate (%)")
    ax2.set_ylabel("State")
    ax2.set_title("Poverty Rate by State (Highest to Lowest)")

    st.pyplot(fig2)

    st.subheader("Brief Interpretation")
    highest = d3.iloc[0]["State"]
    lowest = d3.iloc[-1]["State"]

    st.write(
        f"The states are sorted from highest to lowest poverty rate, which makes it easy to compare burden across states. "
        f"{highest} appears to have the highest poverty rate in this dataset, while {lowest} has the lowest. "
        "This suggests that the share of residents living in poverty is not evenly distributed across the country. "
        "States with higher poverty rates may face greater challenges related to wages, cost of living, and access to opportunity. "
        "States with lower poverty rates may have stronger economic conditions or different population characteristics."
    )
