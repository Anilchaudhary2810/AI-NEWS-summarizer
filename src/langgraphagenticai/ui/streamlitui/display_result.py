import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage


class DisplayResultStreamlit:
    def __init__(self, usecase, graph, user_message, user_controls=None):
        self.usecase = usecase
        self.graph = graph
        self.user_message = user_message
        self.user_controls = user_controls or {}

    def display_result_on_ui(self):
        usecase = self.usecase
        graph = self.graph
        user_message = self.user_message

        if usecase == "Basic Chatbot":
            for event in graph.stream({"messages": ("user", user_message)}):
                for value in event.values():
                    with st.chat_message("user"):
                        st.write(user_message)
                    with st.chat_message("assistant"):
                        st.write(value["messages"].content)

        elif usecase == "Chatbot With Web":
            initial_state = {"messages": [user_message]}
            res = graph.invoke(initial_state)
            for message in res["messages"]:
                if type(message) == HumanMessage:
                    with st.chat_message("user"):
                        st.write(message.content)
                elif type(message) == ToolMessage:
                    with st.chat_message("ai"):
                        st.write("Tool Call Start")
                        st.write(message.content)
                        st.write("Tool Call End")
                elif type(message) == AIMessage and message.content:
                    with st.chat_message("assistant"):
                        st.write(message.content)

        elif usecase == "AI News":
            frequency = str(self.user_message).lower().strip()
            news_config = dict(self.user_controls.get("ai_news_config", {}))
            news_config["frequency"] = frequency or news_config.get("frequency", "weekly")

            with st.spinner("Fetching and summarizing news..."):
                result = graph.invoke(
                    {
                        "messages": [("user", news_config["frequency"])],
                        "news_config": news_config,
                    }
                )

            summary = result.get("summary", "")
            filename = result.get("filename")
            data_filename = result.get("data_filename")
            source_breakdown = result.get("source_breakdown", {})

            if summary:
                st.markdown(summary, unsafe_allow_html=True)
            elif filename:
                try:
                    with open(filename, "r", encoding="utf-8") as file:
                        st.markdown(file.read(), unsafe_allow_html=True)
                except FileNotFoundError:
                    st.error(f"News was not generated or file not found: {filename}")
            else:
                st.error("No summary was generated. Please try again with different filters.")

            if source_breakdown:
                st.subheader("Source Coverage")
                st.json(source_breakdown)

            if filename:
                try:
                    with open(filename, "r", encoding="utf-8") as file:
                        st.download_button(
                            label="Download Markdown Summary",
                            data=file.read(),
                            file_name=filename.split("/")[-1],
                            mime="text/markdown",
                        )
                except Exception:
                    pass

            if data_filename:
                try:
                    with open(data_filename, "r", encoding="utf-8") as file:
                        st.download_button(
                            label="Download JSON Data",
                            data=file.read(),
                            file_name=data_filename.split("/")[-1],
                            mime="application/json",
                        )
                except Exception:
                    pass

            if result.get("total_articles") is not None:
                st.caption(f"Processed {result['total_articles']} articles after filtering.")
