
import json
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import text

from src.assistant.main_pipeline import (
    main_pipeline,
    load_assistant_components,
)
from src.db.database import create_database_engine


load_dotenv()

st.set_page_config(
    page_title="NorthStar | Inventory Advisor",
    page_icon="N",
    layout="wide",
    initial_sidebar_state="expanded",
)


# Application styling

st.markdown(
    """
    <style>
        :root {
            --ns-cream: #F3EFE5;
            --ns-paper: #FAF8F2;
            --ns-white: #FFFFFF;
            --ns-beige: #EEE9DE;
            --ns-border: #E3DCCE;
            --ns-text: #292820;
            --ns-muted: #777365;
            --ns-green: #6F9B78;
        }

        /* Main application background */

        html, body, [data-testid="stAppViewContainer"],
        [data-testid="stMain"], .stApp {
            background-color: var(--ns-paper) !important;
            color: var(--ns-text) !important;
        }

        [data-testid="stHeader"] {
            background-color: var(--ns-paper) !important;
        }

        [data-testid="stToolbar"] {
            background-color: var(--ns-paper) !important;
        }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 2rem;
            max-width: 1150px;
        }

        /* Explicit text colours prevent dark-theme inheritance */

        .stApp,
        .stApp p,
        .stApp span,
        .stApp label,
        .stApp li,
        .stApp h1,
        .stApp h2,
        .stApp h3,
        .stApp h4,
        .stApp h5,
        .stApp h6,
        .stApp [data-testid="stMarkdownContainer"] {
            color: var(--ns-text);
        }

        .stApp [data-testid="stCaptionContainer"],
        .stApp [data-testid="stCaptionContainer"] p {
            color: var(--ns-muted) !important;
        }

        /* Sidebar */

        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div,
        [data-testid="stSidebar"] section {
            background-color: var(--ns-cream) !important;
            color: var(--ns-text) !important;
        }

        [data-testid="stSidebar"] {
            border-right: 1px solid var(--ns-border);
        }

        [data-testid="stSidebar"] * {
            color: var(--ns-text);
        }

        [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: var(--ns-muted) !important;
        }

        .app-subtitle {
            color: var(--ns-muted) !important;
            font-size: 0.76rem;
            letter-spacing: 1.1px;
            font-weight: 600;
        }

        .ns-status {
            display: flex;
            align-items: center;
            gap: 8px;
            color: var(--ns-muted) !important;
            font-size: 0.86rem;
        }

        .ns-status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--ns-green);
            display: inline-block;
            flex-shrink: 0;
        }

        .ns-disclaimer {
            color: var(--ns-muted) !important;
            font-size: 0.76rem;
            line-height: 1.4;
        }

        /* Buttons */

        [data-testid="stButton"] button {
            background-color: var(--ns-white) !important;
            color: var(--ns-text) !important;
            border: 1px solid var(--ns-border) !important;
            border-radius: 9px !important;
        }

        [data-testid="stButton"] button p,
        [data-testid="stButton"] button span {
            color: var(--ns-text) !important;
        }

        [data-testid="stButton"] button:hover {
            background-color: var(--ns-beige) !important;
            border-color: #C9BFAE !important;
        }

        /* Chat messages */

        [data-testid="stChatMessage"] {
            background-color: transparent !important;
            padding: 0.45rem 0;
        }

        [data-testid="stChatMessage"] p,
        [data-testid="stChatMessage"] span,
        [data-testid="stChatMessage"] li {
            color: var(--ns-text) !important;
        }

        /* Chat input and bottom container */

        [data-testid="stBottom"],
        [data-testid="stBottom"] > div,
        [data-testid="stBottomBlockContainer"] {
            background-color: var(--ns-paper) !important;
        }

        [data-testid="stChatInput"] {
            background-color: var(--ns-white) !important;
            border: 1px solid var(--ns-border) !important;
            border-radius: 14px !important;
            padding: 0.25rem !important;
        }

        [data-testid="stChatInput"] > div {
            background-color: var(--ns-white) !important;
            border: none !important;
            box-shadow: none !important;
        }

        [data-testid="stChatInput"] textarea {
            background-color: var(--ns-white) !important;
            color: var(--ns-text) !important;
            -webkit-text-fill-color: var(--ns-text) !important;
            min-height: 48px !important;
            max-height: 72px !important;
        }

        [data-testid="stChatInput"] textarea::placeholder {
            color: #918B7F !important;
            -webkit-text-fill-color: #918B7F !important;
            opacity: 1 !important;
        }

        [data-testid="stChatInput"] button {
            background-color: var(--ns-beige) !important;
            color: var(--ns-text) !important;
        }

        [data-testid="stChatInput"] button svg {
            fill: var(--ns-text) !important;
            color: var(--ns-text) !important;
        }
        
        /* Expanders, metadata and code */

        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E3DCCE !important;
            border-radius: 10px !important;
            overflow: hidden;
        }

        [data-testid="stExpander"] details {
            background-color: #FFFFFF !important;
        }

        [data-testid="stExpander"] summary {
            background-color: #F3EFE5 !important;
            color: #292820 !important;
            border-radius: 9px !important;
        }

        [data-testid="stExpander"] summary:hover {
            background-color: #EEE9DE !important;
        }

        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span,
        [data-testid="stExpander"] summary svg {
            color: #292820 !important;
            fill: #292820 !important;
        }

        [data-testid="stExpander"] [data-testid="stExpanderDetails"] {
            background-color: #FFFFFF !important;
            color: #292820 !important;
            padding: 0.8rem;
        }

        [data-testid="stExpander"] [data-testid="stExpanderDetails"] * {
            color: #292820;
        }

        /* JSON metadata viewer */

        [data-testid="stJson"] {
            background-color: #FAF8F2 !important;
            color: #292820 !important;
            border: 1px solid #E6E0D5;
            border-radius: 8px;
            padding: 12px;
        }

        [data-testid="stJson"] > div,
        [data-testid="stJson"] .react-json-view {
            background-color: #FAF8F2 !important;
            color: #292820 !important;
        }

        [data-testid="stJson"] .react-json-view,
        [data-testid="stJson"] .react-json-view * {
            background-color: transparent !important;
            color: #292820 !important;
        }

        /* SQL and other code blocks */

        [data-testid="stCode"],
        [data-testid="stCodeBlock"] {
            background-color: #F3EFE5 !important;
            border: 1px solid #E3DCCE !important;
            border-radius: 8px;
        }

        [data-testid="stCode"] pre,
        [data-testid="stCodeBlock"] pre,
        [data-testid="stCode"] code,
        [data-testid="stCodeBlock"] code {
            background-color: #F3EFE5 !important;
            color: #292820 !important;
        }

        /* Tables */

        [data-testid="stDataFrame"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E6E0D5 !important;
            border-radius: 9px !important;
            overflow: hidden;
        }

        /* Dividers */

        hr {
            border-color: #E3DCCE !important;
        }


    </style>
    """,
    unsafe_allow_html=True,
)


# Reusable backend resources

@st.cache_resource(show_spinner="Connecting to NorthStarBot database")
def get_database_engine():
    return create_database_engine()


@st.cache_resource(show_spinner="Loading document retrieval components")
def get_rag_components():
    return load_assistant_components()


def check_database_connection(engine):
    if engine is None:
        return False

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return True

    except Exception:
        return False


# Initialise conversation state

if "messages" not in st.session_state:
    st.session_state.messages = []

if "processing" not in st.session_state:
    st.session_state.processing = False


# Response formatting helpers

def safe_json(value):
    try:
        return json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

    except Exception:
        return str(value)


def get_route_label(response):
    route = response.get("route")

    if not route:
        return "UNKNOWN"

    return str(route).upper()


def get_response_status(response):
    return str(response.get("status", "unknown")).upper()


def render_sources(sources):
    if not sources:
        st.caption("No source references were returned.")
        return

    for index, source in enumerate(sources, start=1):

        if isinstance(source, dict):

            document_name = (
                source.get("document_name")
                or source.get("source")
                or source.get("filename")
                or source.get("name")
                or f"Source {index}"
            )

            section = source.get("section")
            version = source.get("version")
            effective_date = source.get("effective_date")

            details = []

            if section:
                details.append(f"Section: {section}")

            if version:
                details.append(f"Version: {version}")

            if effective_date:
                details.append(f"Effective date: {effective_date}")

            st.markdown(f"**{document_name}**")

            if details:
                st.caption(" | ".join(details))

            with st.expander("View source metadata"):
                st.json(source)

        else:
            st.markdown(f"- {str(source)}")


def render_sql_evidence(data):
    if not isinstance(data, dict):
        return

    rows = data.get("rows")

    if isinstance(rows, list) and rows:

        st.markdown("**Query results**")

        if all(isinstance(row, dict) for row in rows):
            st.dataframe(
                rows,
                use_container_width=True,
                hide_index=True,
            )

    sql = data.get("sql")

    if isinstance(sql, str) and sql.strip():

        with st.expander("View generated SQL"):
            st.code(sql, language="sql")


def render_execution_details(response):

    with st.expander("Execution details"):

        st.write("**Pipeline status**")
        st.code(get_response_status(response))

        st.write("**Routing reason**")

        routing_reason = response.get("routing_reason")

        if routing_reason:
            st.write(routing_reason)
        else:
            st.caption("No routing explanation returned.")

        st.write("**Pipeline stage**")

        stage = response.get("stage")

        if stage:
            st.code(stage)
        else:
            st.caption("No failure stage recorded.")

        st.write("**Retrieved data and metadata**")

        data = response.get("data")

        if data is not None:
            st.json(data)
        else:
            st.caption("No additional data returned.")

        model = response.get("model")

        if model:
            st.write(f"**Model:** {model}")

        usage = response.get("usage")

        if usage:
            st.write("**Token usage**")
            st.json(usage)


# Render assistant responses

def render_assistant_response(response):

    answer = response.get("answer")

    if isinstance(answer, str) and answer.strip():
        st.markdown(answer)

    else:
        st.warning("The assistant did not return a usable answer.")

    route = get_route_label(response)
    status = get_response_status(response)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.caption("ROUTE")
        st.markdown(f"**{route}**")

    with col2:
        st.caption("STATUS")
        st.markdown(f"**{status}**")

    if route == "SQL":

        data = response.get("data", {})
        render_sql_evidence(data)

    if route == "HYBRID":

        data = response.get("data", {})

        if isinstance(data, dict):

            sql_data = data.get("sql")

            if isinstance(sql_data, dict):
                with st.expander("SQL evidence"):
                    render_sql_evidence(sql_data)

            forecast_data = data.get("forecast")

            if isinstance(forecast_data, dict):

                with st.expander("Forecast evidence"):
                    st.json(forecast_data)

    if route == "FORECAST":

        data = response.get("data")

        if data is not None:

            with st.expander("Forecast evidence"):
                st.json(data)

    sources = response.get("sources", [])

    if sources:

        with st.expander("Sources and citations", expanded=True):
            render_sources(sources)

    render_execution_details(response)


# Sidebar

with st.sidebar:

    st.title("NorthStarBot")

    st.markdown(
        '<div class="app-subtitle">'
        'DEMAND-DRIVEN INVENTORY ADVISOR'
        '</div>',
        unsafe_allow_html=True,
    )

    st.write("")

    if st.button(
        "＋ New conversation",
        use_container_width=False,
        type="secondary",
    ):
        st.session_state.messages = []
        st.rerun()

    st.divider()

    try:
        engine = get_database_engine()
        database_available = check_database_connection(engine)

        if database_available:
            st.markdown(
                '<div class="ns-status">'
                '<span class="ns-status-dot"></span>'
                '<span>Database Connection Operational</span>'
                '</div>',
                unsafe_allow_html=True,
            )

        else:
            st.markdown(
                '<div class="ns-status">'
                '<span style="width:8px;height:8px;border-radius:50%;'
                'background:#C58B65;display:inline-block;"></span>'
                '<span>Database unavailable</span>'
                '</div>',
                unsafe_allow_html=True,
            )

    except Exception as exc:

        engine = None
        database_available = False

        st.markdown(
            '<div class="ns-status">'
            '<span style="width:8px;height:8px;border-radius:50%;'
            'background:#B86D62;display:inline-block;"></span>'
            '<span>Unavailable</span>'
            '</div>',
            unsafe_allow_html=True,
        )

        with st.expander("Connection details"):
            st.code(str(exc))

    st.divider()

    st.caption("Internal decision-support prototype")

    st.markdown(
        '<div class="ns-disclaimer">'
        'Answers depend on the availability and quality of source data.'
        '</div>',
        unsafe_allow_html=True,
    )


# Main chat area

st.title("NorthStar Inventory Advisor")

st.markdown(
    """
    Ask questions about NorthStar's products, sales,
    inventory, warehouses, suppliers and company policies.
    """
)

st.markdown(
    """
    Use natural language to retrieve business information and operational insights.
    """
)

st.divider()


# Welcome screen

if not st.session_state.messages:


    st.markdown(
        "Ask something like:")

    st.write("")

    example_questions = [
        "Which warehouse is over capacity and what do our guidelines recommend?",
        "How many Air Fryer 4L units did we ship in November 2025 compared with November 2024?",
        "What is the eight-week outlook for Heating products?",
        "Which vendor has the largest lead-time delay?",
        "What is the current return window for defective products?",
    ]

    for index, question in enumerate(example_questions):

        if st.button(
            question,
            key=f"example_{index}",
            use_container_width=True,
        ):

            st.session_state.pending_query = question
            st.rerun()


# Display conversation history

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        if message["role"] == "user":

            st.markdown(message["content"])

        else:

            render_assistant_response(message["response"])


# Chat input

pending_query = st.session_state.pop("pending_query", None)

user_query = st.chat_input(
    "Ask NorthStarBot a question",
    disabled=st.session_state.processing,
)

query = user_query or pending_query


# Process user question

if query:

    query = query.strip()

    if query:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": query,
            }
        )

        with st.spinner("NorthStarBot is analysing your question"):

            try:

                rag_components = get_rag_components()

                response = main_pipeline(
                    query=query,
                    engine=engine,
                    rag_components=rag_components,
                )

                if not isinstance(response, dict):
                    raise ValueError(
                        "The assistant returned an invalid response."
                    )

            except Exception as exc:

                response = {
                    "status": "error",
                    "route": "UNKNOWN",
                    "answer": (
                        "The assistant encountered an unexpected error "
                        "while processing your question."
                    ),
                    "sources": [],
                    "error": str(exc),
                }

        st.session_state.messages.append(
            {
                "role": "assistant",
                "response": response,
            }
        )

        st.rerun()
