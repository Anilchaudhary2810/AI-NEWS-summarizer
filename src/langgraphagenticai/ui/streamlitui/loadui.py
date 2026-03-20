import os
import streamlit as st

from src.langgraphagenticai.ui.uiconfigfile import Config


class LoadStreamlitUI:
    def __init__(self):
        self.config = Config()
        self.user_controls = {}

    @staticmethod
    def _init_session_state():
        defaults = {
            "timeframe": "",
            "IsFetchButtonClicked": False,
            "ai_news_config": {},
            "news_frequency": "weekly",
            "news_geography": "Global",
            "news_focus_topics": ["LLMs", "AI Agents", "Enterprise AI"],
            "news_max_results": 20,
            "news_summary_style": "Concise Bullet Digest",
            "news_deduplicate": True,
            "news_include_domains": "",
            "news_exclude_domains": "",
        }
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    @staticmethod
    def _apply_news_preset(preset: str):
        if preset == "Daily Fast Brief":
            st.session_state.news_frequency = "daily"
            st.session_state.news_max_results = 12
            st.session_state.news_summary_style = "Concise Bullet Digest"
            st.session_state.news_focus_topics = ["LLMs", "AI Agents"]
        elif preset == "Founder Radar":
            st.session_state.news_frequency = "weekly"
            st.session_state.news_max_results = 24
            st.session_state.news_summary_style = "Founder/Product Lens"
            st.session_state.news_focus_topics = ["Startups and Funding", "Enterprise AI", "LLMs"]
        elif preset == "Policy Watch":
            st.session_state.news_frequency = "monthly"
            st.session_state.news_max_results = 24
            st.session_state.news_summary_style = "Analyst Brief"
            st.session_state.news_focus_topics = ["Policy and Regulation", "AI Safety", "Open Source Models"]

    def load_streamlit_ui(self):
        st.set_page_config(page_title="AI " + self.config.get_page_title(), layout="wide")
        self._init_session_state()

        st.markdown(
            """
            <style>
            .hero-card {
                border: 1px solid rgba(120, 120, 120, 0.25);
                border-radius: 14px;
                padding: 14px 18px;
                background: var(--secondary-background-color);
                margin-bottom: 10px;
            }
            .soft-note {
                border-left: 4px solid var(--primary-color);
                padding: 8px 12px;
                background: rgba(127, 127, 127, 0.08);
                border-radius: 8px;
                margin: 8px 0 14px 0;
            }

            /* Secondary button readability */
            div.stButton > button[kind="secondary"] {
                background: var(--background-color);
                color: var(--text-color);
                border: 1px solid rgba(120, 120, 120, 0.35);
                font-weight: 600;
            }
            div.stButton > button[kind="secondary"]:hover {
                background: var(--secondary-background-color);
                color: var(--text-color);
                border-color: var(--primary-color);
            }

            /* Primary button readability */
            div.stButton > button[kind="primary"] {
                background: #0b5fff;
                color: #ffffff;
                border: 1px solid #0b5fff;
                font-weight: 700;
            }
            div.stButton > button[kind="primary"]:hover {
                background: #084ad1;
                color: #ffffff;
                border-color: #084ad1;
            }

            /* Better input text contrast */
            .stTextInput input,
            .stTextArea textarea,
            .stSelectbox div[data-baseweb="select"] *,
            .stMultiSelect div[data-baseweb="select"] * {
                color: var(--text-color) !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="hero-card">
                <h3 style="margin: 0 0 6px 0;">AI News Copilot</h3>
                <p style="margin: 0;">Track latest AI updates with smart filters, focused summaries, and downloadable reports.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.sidebar:
            st.title("Control Center")
            st.caption("Tune the model and news settings before running.")

            llm_options = self.config.get_llm_options()
            usecase_options = self.config.get_usecase_options()

            self.user_controls["selected_llm"] = st.selectbox("LLM Provider", llm_options)

            if self.user_controls["selected_llm"] == "Groq":
                model_options = self.config.get_groq_model_options()
                self.user_controls["selected_groq_model"] = st.selectbox("Model", model_options)
                self.user_controls["GROQ_API_KEY"] = st.session_state["GROQ_API_KEY"] = st.text_input(
                    "GROQ API Key", type="password", help="Required for all chat and summarization features."
                )
                if not self.user_controls["GROQ_API_KEY"]:
                    st.warning("Add your GROQ key to unlock responses. https://console.groq.com/keys")

            self.user_controls["selected_usecase"] = st.selectbox("Mode", usecase_options)

            if self.user_controls["selected_usecase"] in ["Chatbot With Web", "AI News"]:
                os.environ["TAVILY_API_KEY"] = self.user_controls["TAVILY_API_KEY"] = st.session_state[
                    "TAVILY_API_KEY"
                ] = st.text_input("TAVILY API Key", type="password", help="Required for web/news retrieval.")

                if not self.user_controls["TAVILY_API_KEY"]:
                    st.warning("Add your TAVILY key for web/news fetch. https://app.tavily.com/home")

            if self.user_controls["selected_usecase"] == "AI News":
                st.divider()
                st.subheader("News Controls")

                st.markdown("<div class='soft-note'>Quick presets help you configure faster.</div>", unsafe_allow_html=True)
                c1, c2, c3 = st.columns(3)
                with c1:
                    if st.button("Daily Brief", use_container_width=True):
                        self._apply_news_preset("Daily Fast Brief")
                with c2:
                    if st.button("Founder", use_container_width=True):
                        self._apply_news_preset("Founder Radar")
                with c3:
                    if st.button("Policy", use_container_width=True):
                        self._apply_news_preset("Policy Watch")

                time_frame = st.selectbox(
                    "Time Frame",
                    ["daily", "weekly", "monthly", "yearly"],
                    key="news_frequency",
                    format_func=lambda x: x.capitalize(),
                    help="Choose the time horizon for article retrieval.",
                )
                geography = st.selectbox(
                    "Geography",
                    ["Global", "India", "United States", "Europe", "Asia-Pacific"],
                    key="news_geography",
                )
                focus_topics = st.multiselect(
                    "Focus Topics",
                    [
                        "LLMs",
                        "AI Agents",
                        "Open Source Models",
                        "Policy and Regulation",
                        "Startups and Funding",
                        "Enterprise AI",
                        "Robotics",
                        "AI Safety",
                    ],
                    key="news_focus_topics",
                )
                max_results = st.slider("Max Articles", min_value=8, max_value=40, step=2, key="news_max_results")
                summary_style = st.selectbox(
                    "Summary Style",
                    ["Concise Bullet Digest", "Analyst Brief", "Founder/Product Lens"],
                    key="news_summary_style",
                )
                deduplicate = st.toggle("Remove duplicate stories", key="news_deduplicate")

                with st.expander("Advanced Source Filters"):
                    include_domains = st.text_input("Include domains (comma-separated)", key="news_include_domains")
                    exclude_domains = st.text_input("Exclude domains (comma-separated)", key="news_exclude_domains")

                st.session_state.ai_news_config = {
                    "frequency": time_frame,
                    "geography": geography,
                    "focus_topics": focus_topics,
                    "max_results": max_results,
                    "summary_style": summary_style,
                    "deduplicate": deduplicate,
                    "include_domains": st.session_state.news_include_domains,
                    "exclude_domains": st.session_state.news_exclude_domains,
                }
                self.user_controls["ai_news_config"] = st.session_state.ai_news_config

                st.caption(
                    f"Ready: {time_frame.capitalize()} | {geography} | {len(focus_topics)} topics | {max_results} articles"
                )

                if st.button("Generate AI News Summary", type="primary", use_container_width=True):
                    st.session_state.IsFetchButtonClicked = True
                    st.session_state.timeframe = time_frame

        return self.user_controls
