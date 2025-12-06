import os
import requests
import streamlit as st
import pandas as pd
from tavily import TavilyClient

# -------------------------------------------------
# Page config
# -------------------------------------------------
st.set_page_config(
    page_title="Emissions Dashboard",
    layout="wide"
)


# -------------------------------------------------
# Data loading
# -------------------------------------------------
@st.cache_data
def load_data():
    """
    Expects a CSV at: data/emissions.csv
    Columns (example):
        year,country,sector,industry,emissions_mtco2
    """
    df = pd.read_csv("data/emissions.csv")
    return df

df = load_data()

# -------------------------------------------------
# Helper: Answer questions using dashboard data
# -------------------------------------------------
def answer_data_question(question: str, df_view: pd.DataFrame) -> str:
    if df_view.empty:
        return (
            "There is no data for the current filters. "
            "Try selecting more years, countries, or sectors in the sidebar."
        )

    q = question.lower()

    # 1) Highest emitting sector
    if "highest" in q and "sector" in q:
        group = (
            df_view.groupby("sector")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("emissions_mtco2", ascending=False)
        )
        top = group.iloc[0]
        return (
            f"Based on the current filters, **{top['sector']}** has the highest emissions: "
            f"**{top['emissions_mtco2']:.1f} MtCO₂**."
        )

    # 2) Highest emitting industry
    if "highest" in q and "industry" in q:
        group = (
            df_view.groupby("industry")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("emissions_mtco2", ascending=False)
        )
        top = group.iloc[0]
        return (
            f"Based on the current filters, **{top['industry']}** is the highest emitting industry "
            f"with **{top['emissions_mtco2']:.1f} MtCO₂**."
        )

    # 3) Total emissions
    if "total" in q or "overall" in q or "sum" in q:
        total = df_view["emissions_mtco2"].sum()
        return (
            f"For the selected years, countries and sectors, the **total emissions** are "
            f"**{total:.1f} MtCO₂**."
        )

    # 4) Trend over years
    if "trend" in q or "increasing" in q or "decreasing" in q:
        trend = (
            df_view.groupby("year")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("year")
        )
        if len(trend) < 2:
            return (
                "There is not enough year-wise data in the current filters to analyse a trend. "
                "Try selecting more years."
            )
        first_year, first_val = trend.iloc[0]["year"], trend.iloc[0]["emissions_mtco2"]
        last_year, last_val = trend.iloc[-1]["year"], trend.iloc[-1]["emissions_mtco2"]
        change = last_val - first_val
        if change > 0:
            direction = "increased"
        elif change < 0:
            direction = "decreased"
        else:
            direction = "remained roughly the same"

        return (
            f"From **{int(first_year)}** to **{int(last_year)}**, total emissions have "
            f"**{direction}** from **{first_val:.1f} MtCO₂** to **{last_val:.1f} MtCO₂** "
            f"(change of **{change:+.1f} MtCO₂**)."
        )

    # 5) Fallback
    return (
        "Right now, I can answer questions like:\n"
        "- *Which sector has the highest emissions?*\n"
        "- *Which industry emits the most?*\n"
        "- *What is the total emissions for the selected filters?*\n"
        "- *What is the emissions trend over the years?*\n\n"
        "Try rephrasing your question using words like **sector**, **industry**, **total**, or **trend**."
    )

# -------------------------------------------------
# Helper: Answer questions using internet (Tavily + OpenRouter)
# -------------------------------------------------
def answer_internet_question(question: str) -> str:
    try:
        tavily_api_key = os.getenv("TAVILY_API_KEY")
        openrouter_api_key = os.getenv("OPENROUTER_API_KEY")

        if not tavily_api_key or not openrouter_api_key:
            return (
                "⚠️ Internet insights is not fully configured.\n\n"
                "Missing API keys (`TAVILY_API_KEY` or `OPENROUTER_API_KEY`).\n"
                "Make sure you set them as environment variables and restart the terminal."
            )

        tavily = TavilyClient(api_key=tavily_api_key)

        # 1) Web search via Tavily
        search_results = tavily.search(query=question, max_results=5)

        gathered_info = ""
        for item in search_results.get("results", []):
            title = item.get("title", "")
            snippet = item.get("content", "")
            url = item.get("url", "")
            gathered_info += f"Title: {title}\nSummary: {snippet}\nURL: {url}\n\n"

        if not gathered_info:
            return "I couldn't find relevant sources on the internet for that question."

        # 2) Summarise with OpenRouter
        prompt = f"""
        The user asked: {question}

        Here are search results from the internet:
        {gathered_info}

        Give a clear, well-structured answer with:
        - A short 2–3 line summary
        - 4–6 bullet points with important insights
        - Mention solutions / mitigation strategies if relevant
        - End with 1 follow-up question the user might ask.
        """

        headers = {
            "Authorization": f"Bearer {openrouter_api_key}",
            "Content-Type": "application/json",
            # Optional but recommended by OpenRouter:
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Emissions Dashboard",
        }

        payload = {
            "model": "mistralai/mixtral-8x7b-instruct",  # good, capable free-ish model
            "messages": [
                {"role": "system", "content": "You are an expert on climate change and emissions."},
                {"role": "user", "content": prompt},
            ],
        }

        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60,
        )

        if resp.status_code != 200:
            return f"⚠️ Error from OpenRouter API: {resp.status_code} - {resp.text}"

        data = resp.json()
        answer = data["choices"][0]["message"]["content"]
        return answer

    except Exception as e:
        return f"⚠️ Error while fetching internet insights:\n\n`{e}`"

# -------------------------------------------------
# Session state init
# -------------------------------------------------
if "chat_history" not in st.session_state:
    # list of {"role": "user"/"assistant", "content": "..."}
    st.session_state["chat_history"] = []

if "chat_mode" not in st.session_state:
    st.session_state["chat_mode"] = "Dashboard data"

# -------------------------------------------------
# Sidebar filters
# -------------------------------------------------
st.sidebar.title("Filters")

years = sorted(df["year"].unique())
countries = sorted(df["country"].unique())
sectors = sorted(df["sector"].unique())

selected_year = st.sidebar.multiselect("Year", years, default=years)
selected_country = st.sidebar.multiselect("Country", countries, default=countries)
selected_sector = st.sidebar.multiselect("Sector", sectors, default=sectors)

filtered_df = df[
    (df["year"].isin(selected_year)) &
    (df["country"].isin(selected_country)) &
    (df["sector"].isin(selected_sector))
]

# -------------------------------------------------
# Layout: charts (left) + chat (right)
# -------------------------------------------------
col_main, col_chat = st.columns([2, 1])

# ---------- LEFT: Dashboard ----------
with col_main:
    st.title("🌍 Emissions Dashboard")
    st.markdown(
        """
        ℹ️ **About this dashboard**  
        This dashboard visualizes carbon emissions across sectors and industries.
        Use the filters on the left to explore trends, comparisons, and sector-wise insights.
        The chat panel on the right lets you:
        - Ask questions about the dataset  
        - Fetch and summarize climate-related information from the internet  
        """
    )

    if filtered_df.empty:
        st.warning("No data available for the selected filters.")
    else:
        total_emissions = filtered_df["emissions_mtco2"].sum()
        st.metric("Total Emissions (MtCO₂)", f"{total_emissions:,.1f}")

        st.subheader("Emissions by Sector")
        sector_group = (
            filtered_df.groupby("sector")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("emissions_mtco2", ascending=False)
        )
        st.bar_chart(
            data=sector_group,
            x="sector",
            y="emissions_mtco2"
        )

        st.subheader("Emissions by Industry")
        industry_group = (
            filtered_df.groupby("industry")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("emissions_mtco2", ascending=False)
        )
        st.bar_chart(
            data=industry_group,
            x="industry",
            y="emissions_mtco2"
        )

        st.subheader("Emissions Trend Over Years")
        trend_group = (
            filtered_df.groupby("year")["emissions_mtco2"]
            .sum()
            .reset_index()
            .sort_values("year")
        )
        st.line_chart(
            data=trend_group,
            x="year",
            y="emissions_mtco2"
        )

# ---------- RIGHT: Chat ----------
with col_chat:
    st.subheader("💬 Emissions Assistant")
    if st.button("🧹 Clear chat"):
        st.session_state["chat_history"] = []


    chat_mode = st.radio(
        "Ask about:",
        ["Dashboard data", "Internet insights"],
        index=0 if st.session_state["chat_mode"] == "Dashboard data" else 1
    )
    st.session_state["chat_mode"] = chat_mode

    st.markdown(
        "- **Dashboard data** — Ask about sectors, industries, totals or trends from the charts.\n"
        "- **Internet insights** — Ask broader questions (policies, net-zero targets, sector strategies, etc.)."
    )

    # Show existing chat history
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input at bottom
    user_message = st.chat_input("Type your question...")

    if user_message:
        # 1) Show user message immediately
        st.session_state["chat_history"].append(
            {"role": "user", "content": user_message}
        )
        with st.chat_message("user"):
            st.markdown(user_message)

        # 2) Generate reply based on mode
        if chat_mode == "Dashboard data":
            reply = answer_data_question(user_message, filtered_df)
        else:
            ai_answer = answer_internet_question(user_message)
            reply = f"🌐 **Internet Insights**\n\n{ai_answer}"

        # 3) Store and show assistant reply
        st.session_state["chat_history"].append(
            {"role": "assistant", "content": reply}
        )
        with st.chat_message("assistant"):
            st.markdown(reply)











# import os
# import streamlit as st
# import pandas as pd
# from tavily import TavilyClient
# # from openai import OpenAI


# # st.write("TAVILY_API_KEY seen?", bool(os.getenv("TAVILY_API_KEY")))
# # st.write("OPENAI_API_KEY seen?", bool(os.getenv("OPENAI_API_KEY")))

# # -------------------------------------------------
# # Page config
# # -------------------------------------------------
# st.set_page_config(
#     page_title="Emissions Dashboard",
#     layout="wide"
# )

# # -------------------------------------------------
# # Data loading
# # -------------------------------------------------
# @st.cache_data
# def load_data():
#     """
#     Expects a CSV at: data/emissions.csv
#     Columns (example):
#         year,country,sector,industry,emissions_mtco2
#     """
#     df = pd.read_csv("data/emissions.csv")
#     return df

# df = load_data()

# # -------------------------------------------------
# # Helper: Answer questions using dashboard data
# # -------------------------------------------------
# def answer_data_question(question: str, df_view: pd.DataFrame) -> str:
#     if df_view.empty:
#         return (
#             "There is no data for the current filters. "
#             "Try selecting more years, countries, or sectors in the sidebar."
#         )

#     q = question.lower()

#     # 1) Highest emitting sector
#     if "highest" in q and "sector" in q:
#         group = (
#             df_view.groupby("sector")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("emissions_mtco2", ascending=False)
#         )
#         top = group.iloc[0]
#         return (
#             f"Based on the current filters, **{top['sector']}** has the highest emissions: "
#             f"**{top['emissions_mtco2']:.1f} MtCO₂**."
#         )

#     # 2) Highest emitting industry
#     if "highest" in q and "industry" in q:
#         group = (
#             df_view.groupby("industry")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("emissions_mtco2", ascending=False)
#         )
#         top = group.iloc[0]
#         return (
#             f"Based on the current filters, **{top['industry']}** is the highest emitting industry "
#             f"with **{top['emissions_mtco2']:.1f} MtCO₂**."
#         )

#     # 3) Total emissions
#     if "total" in q or "overall" in q or "sum" in q:
#         total = df_view["emissions_mtco2"].sum()
#         return (
#             f"For the selected years, countries and sectors, the **total emissions** are "
#             f"**{total:.1f} MtCO₂**."
#         )

#     # 4) Trend over years
#     if "trend" in q or "increasing" in q or "decreasing" in q:
#         trend = (
#             df_view.groupby("year")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("year")
#         )
#         if len(trend) < 2:
#             return (
#                 "There is not enough year-wise data in the current filters to analyse a trend. "
#                 "Try selecting more years."
#             )
#         first_year, first_val = trend.iloc[0]["year"], trend.iloc[0]["emissions_mtco2"]
#         last_year, last_val = trend.iloc[-1]["year"], trend.iloc[-1]["emissions_mtco2"]
#         change = last_val - first_val
#         if change > 0:
#             direction = "increased"
#         elif change < 0:
#             direction = "decreased"
#         else:
#             direction = "remained roughly the same"

#         return (
#             f"From **{int(first_year)}** to **{int(last_year)}**, total emissions have "
#             f"**{direction}** from **{first_val:.1f} MtCO₂** to **{last_val:.1f} MtCO₂** "
#             f"(change of **{change:+.1f} MtCO₂**)."
#         )

#     # 5) Fallback
#     return (
#         "Right now, I can answer questions like:\n"
#         "- *Which sector has the highest emissions?*\n"
#         "- *Which industry emits the most?*\n"
#         "- *What is the total emissions for the selected filters?*\n"
#         "- *What is the emissions trend over the years?*\n\n"
#         "Try rephrasing your question using words like **sector**, **industry**, **total**, or **trend**."
#     )

# # -------------------------------------------------
# # Helper: Answer questions using internet (Tavily + OpenAI)
# # -------------------------------------------------
# def answer_internet_question(question: str) -> str:
#     try:
#         tavily_api_key = os.getenv("TAVILY_API_KEY")
#         openai_api_key = os.getenv("OPENAI_API_KEY")

#         if not tavily_api_key or not openai_api_key:
#             return (
#                 "⚠️ Internet insights is not fully configured.\n\n"
#                 "Missing API keys (`TAVILY_API_KEY` or `OPENAI_API_KEY`).\n"
#                 "Make sure you set them as environment variables and restart the terminal."
#             )

#         tavily = TavilyClient(api_key=tavily_api_key)
#         openai_client = OpenAI(api_key=openai_api_key)

#         # 1) Web search
#         search_results = tavily.search(query=question, max_results=5)

#         gathered_info = ""
#         for item in search_results.get("results", []):
#             title = item.get("title", "")
#             snippet = item.get("content", "")
#             url = item.get("url", "")
#             gathered_info += f"Title: {title}\nSummary: {snippet}\nURL: {url}\n\n"

#         if not gathered_info:
#             return "I couldn't find relevant sources on the internet for that question."

#         # 2) Summarise with OpenAI
#         prompt = f"""
#         The user asked: {question}

#         Here are search results from the internet:
#         {gathered_info}

#         Give a clear, well-structured answer with:
#         - A short 2–3 line summary
#         - 4–6 bullet points with important insights
#         - Mention solutions / mitigation strategies if relevant
#         - End with 1 follow-up question the user might ask.
#         """

#         response = openai_client.chat.completions.create(
#             model="gpt-4o-mini",
#             messages=[{"role": "user", "content": prompt}],
#         )
#         answer = response.choices[0].message.content
#         return answer

#     except Exception as e:
#         return f"⚠️ Error while fetching internet insights:\n\n`{e}`"

# # -------------------------------------------------
# # Session state init
# # -------------------------------------------------
# if "chat_history" not in st.session_state:
#     # list of {"role": "user"/"assistant", "content": "..."}
#     st.session_state["chat_history"] = []

# if "chat_mode" not in st.session_state:
#     st.session_state["chat_mode"] = "Dashboard data"

# # -------------------------------------------------
# # Sidebar filters
# # -------------------------------------------------
# st.sidebar.title("Filters")

# years = sorted(df["year"].unique())
# countries = sorted(df["country"].unique())
# sectors = sorted(df["sector"].unique())

# selected_year = st.sidebar.multiselect("Year", years, default=years)
# selected_country = st.sidebar.multiselect("Country", countries, default=countries)
# selected_sector = st.sidebar.multiselect("Sector", sectors, default=sectors)

# filtered_df = df[
#     (df["year"].isin(selected_year)) &
#     (df["country"].isin(selected_country)) &
#     (df["sector"].isin(selected_sector))
# ]

# # -------------------------------------------------
# # Layout: charts (left) + chat (right)
# # -------------------------------------------------
# col_main, col_chat = st.columns([2, 1])

# # ---------- LEFT: Dashboard ----------
# with col_main:
#     st.title("🌍 Emissions Dashboard")
#     st.markdown(
#         """
#         Explore emissions from different **industries and sectors**.  
#         Use the filters on the left to narrow down the data.
#         """
#     )

#     if filtered_df.empty:
#         st.warning("No data available for the selected filters.")
#     else:
#         total_emissions = filtered_df["emissions_mtco2"].sum()
#         st.metric("Total Emissions (MtCO₂)", f"{total_emissions:,.1f}")

#         st.subheader("Emissions by Sector")
#         sector_group = (
#             filtered_df.groupby("sector")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("emissions_mtco2", ascending=False)
#         )
#         st.bar_chart(
#             data=sector_group,
#             x="sector",
#             y="emissions_mtco2"
#         )

#         st.subheader("Emissions by Industry")
#         industry_group = (
#             filtered_df.groupby("industry")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("emissions_mtco2", ascending=False)
#         )
#         st.bar_chart(
#             data=industry_group,
#             x="industry",
#             y="emissions_mtco2"
#         )

#         st.subheader("Emissions Trend Over Years")
#         trend_group = (
#             filtered_df.groupby("year")["emissions_mtco2"]
#             .sum()
#             .reset_index()
#             .sort_values("year")
#         )
#         st.line_chart(
#             data=trend_group,
#             x="year",
#             y="emissions_mtco2"
#         )

# # ---------- RIGHT: Chat ----------
# with col_chat:
#     st.subheader("💬 Emissions Assistant")

#     chat_mode = st.radio(
#         "Ask about:",
#         ["Dashboard data", "Internet insights"],
#         index=0 if st.session_state["chat_mode"] == "Dashboard data" else 1
#     )
#     st.session_state["chat_mode"] = chat_mode

#     st.markdown(
#         "- **Dashboard data** — Ask about sectors, industries, totals or trends from the charts.\n"
#         "- **Internet insights** — Ask broader questions (policies, net-zero targets, sector strategies, etc.)."
#     )

#     # Show existing chat history
#     for msg in st.session_state["chat_history"]:
#         with st.chat_message(msg["role"]):
#             st.markdown(msg["content"])

#     # Chat input at bottom
#     user_message = st.chat_input("Type your question...")

#     if user_message:
#         # 1) Show user message immediately
#         st.session_state["chat_history"].append(
#             {"role": "user", "content": user_message}
#         )
#         with st.chat_message("user"):
#             st.markdown(user_message)

#         # 2) Generate reply based on mode
#         if chat_mode == "Dashboard data":
#             reply = answer_data_question(user_message, filtered_df)
#         else:
#             reply = answer_internet_question(user_message)

#         # 3) Store and show assistant reply
#         st.session_state["chat_history"].append(
#             {"role": "assistant", "content": reply}
#         )
#         with st.chat_message("assistant"):
#             st.markdown(reply)
