import os
import streamlit as st

from src.langgraphagenticai.ui.uiconfigfile import Config


class LoadStreamlitUI:
    def __init__(self):
        self.config = Config()
        self.user_controls = {}

    def load_streamlit_ui(self):
        st.set_page_config(page_title="AI " + self.config.get_page_title(), layout="wide")
        st.header("AI " + self.config.get_page_title())

        if "timeframe" not in st.session_state:
            st.session_state.timeframe = ""
        if "IsFetchButtonClicked" not in st.session_state:
            st.session_state.IsFetchButtonClicked = False
        if "ai_news_config" not in st.session_state:
            st.session_state.ai_news_config = {}

        with st.sidebar:
            llm_options = self.config.get_llm_options()
            usecase_options = self.config.get_usecase_options()

            self.user_controls["selected_llm"] = st.selectbox("Select LLM", llm_options)

            if self.user_controls["selected_llm"] == "Groq":
                model_options = self.config.get_groq_model_options()
                self.user_controls["selected_groq_model"] = st.selectbox("Select Model", model_options)
                self.user_controls["GROQ_API_KEY"] = st.session_state["GROQ_API_KEY"] = st.text_input(
                    "API Key", type="password"
                )
                if not self.user_controls["GROQ_API_KEY"]:
                    st.warning("Please enter your GROQ API key to proceed. Don't have one? https://console.groq.com/keys")

            self.user_controls["selected_usecase"] = st.selectbox("Select Usecases", usecase_options)

            if self.user_controls["selected_usecase"] in ["Chatbot With Web", "AI News"]:
                os.environ["TAVILY_API_KEY"] = self.user_controls["TAVILY_API_KEY"] = st.session_state[
                    "TAVILY_API_KEY"
                ] = st.text_input("TAVILY API KEY", type="password")

                if not self.user_controls["TAVILY_API_KEY"]:
                    st.warning("Please enter your TAVILY API key to proceed. Don't have one? https://app.tavily.com/home")

            if self.user_controls["selected_usecase"] == "AI News":
                st.subheader("AI News Explorer")

                time_frame = st.selectbox(
                    "Select Time Frame",
                    ["Daily", "Weekly", "Monthly", "Yearly"],
                    index=1,
                )
                geography = st.selectbox(
                    "Geography",
                    ["Global", "India", "United States", "Europe", "Asia-Pacific"],
                    index=0,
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
                    default=["LLMs", "AI Agents", "Enterprise AI"],
                )
                max_results = st.slider("Max Articles", min_value=8, max_value=40, value=20, step=2)
                summary_style = st.selectbox(
                    "Summary Style",
                    ["Concise Bullet Digest", "Analyst Brief", "Founder/Product Lens"],
                    index=0,
                )
                deduplicate = st.checkbox("Remove duplicate stories", value=True)
                include_domains = st.text_input("Include domains (comma-separated)", value="")
                exclude_domains = st.text_input("Exclude domains (comma-separated)", value="")

                st.session_state.ai_news_config = {
                    "frequency": time_frame.lower(),
                    "geography": geography,
                    "focus_topics": focus_topics,
                    "max_results": max_results,
                    "summary_style": summary_style,
                    "deduplicate": deduplicate,
                    "include_domains": include_domains,
                    "exclude_domains": exclude_domains,
                }
                self.user_controls["ai_news_config"] = st.session_state.ai_news_config

                if st.button("Fetch Latest AI News", use_container_width=True):
                    st.session_state.IsFetchButtonClicked = True
                    st.session_state.timeframe = time_frame.lower()

        return self.user_controls
