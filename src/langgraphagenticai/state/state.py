from typing_extensions import TypedDict,List
from langgraph.graph.message import add_messages
from typing import Annotated


class State(TypedDict, total=False):
    """
    Represent the structure of the state used in graph
    """
    messages: Annotated[List,add_messages]
    news_config: dict
    frequency: str
    news_data: list
    summary: str
    filename: str
    data_filename: str
    source_breakdown: dict
    total_articles: int
