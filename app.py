import logging
from typing import Optional as _Optional

import streamlit as st
import cohere

from code_reviewer.config import COHERE_API_KEY
from code_reviewer.prompt_flow import execute_rag_flow

# Configure logging for Streamlit
logging.basicConfig(level=logging.INFO, force=True)
logger = logging.getLogger(__name__)

# Initialize the Cohere client with error handling
client: _Optional[cohere.Client]
try:
    if COHERE_API_KEY:
        client = cohere.Client(api_key=COHERE_API_KEY)
        logger.info("Cohere client initialized successfully")
    else:
        client = None
        logger.error("Cohere API key not found")
except Exception as e:
    client = None
    logger.error(f"Failed to initialize Cohere client: {e}")

# Page configuration
st.set_page_config(
    page_title="Code Reviewer | AI Assistant",
    page_icon="</>",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for professional styling
st.markdown(
    """
    <style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* Root variables */
    :root {
        --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        --secondary-gradient: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        --success-color: #10b981;
        --warning-color: #f59e0b;
        --error-color: #ef4444;
        --bg-dark: #0f172a;
        --bg-card: #1e293b;
        --text-primary: #f8fafc;
        --text-secondary: #94a3b8;
        --border-color: #334155;
    }

    /* Global styles */
    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Main container styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* Custom header */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
    }

    .main-header h1 {
        color: white;
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.5px;
    }

    .main-header p {
        color: rgba(255, 255, 255, 0.85);
        font-size: 1.05rem;
        margin: 0.5rem 0 0 0;
        font-weight: 400;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
        border-right: 1px solid #334155;
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 2rem;
    }

    /* Sidebar header */
    .sidebar-header {
        text-align: center;
        padding: 1.5rem 1rem;
        border-bottom: 1px solid #334155;
        margin-bottom: 1.5rem;
    }

    .sidebar-logo {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    .sidebar-title {
        color: #f8fafc;
        font-size: 1.1rem;
        font-weight: 600;
        margin: 0;
    }

    .sidebar-subtitle {
        color: #94a3b8;
        font-size: 0.8rem;
        margin: 0.25rem 0 0 0;
    }

    /* Status card */
    .status-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1rem;
        margin: 1rem 0;
    }

    .status-indicator {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.75rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }

    .status-connected {
        background: rgba(16, 185, 129, 0.15);
        border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .status-disconnected {
        background: rgba(239, 68, 68, 0.15);
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    .status-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        animation: pulse 2s infinite;
    }

    .status-dot.connected {
        background: #10b981;
        box-shadow: 0 0 10px rgba(16, 185, 129, 0.5);
    }

    .status-dot.disconnected {
        background: #ef4444;
        box-shadow: 0 0 10px rgba(239, 68, 68, 0.5);
    }

    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }

    /* Stats badge */
    .stats-badge {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 0.75rem 1rem;
        border-radius: 10px;
        text-align: center;
        margin: 1rem 0;
    }

    .stats-number {
        font-size: 1.5rem;
        font-weight: 700;
    }

    .stats-label {
        font-size: 0.75rem;
        opacity: 0.9;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Welcome section */
    .welcome-section {
        text-align: center;
        padding: 3rem 2rem;
    }

    .welcome-icon {
        font-size: 4rem;
        margin-bottom: 1rem;
    }

    .welcome-title {
        font-size: 1.75rem;
        font-weight: 600;
        color: #f8fafc;
        margin-bottom: 0.5rem;
    }

    .welcome-subtitle {
        color: #94a3b8;
        font-size: 1rem;
        max-width: 500px;
        margin: 0 auto 2rem auto;
    }

    /* Feature cards */
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 1rem;
        margin: 2rem 0;
    }

    .feature-card {
        background: linear-gradient(145deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.5rem;
        transition: all 0.3s ease;
    }

    .feature-card:hover {
        border-color: #667eea;
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.2);
    }

    .feature-icon {
        font-size: 1.75rem;
        margin-bottom: 0.75rem;
    }

    .feature-title {
        color: #f8fafc;
        font-weight: 600;
        font-size: 1rem;
        margin-bottom: 0.5rem;
    }

    .feature-desc {
        color: #94a3b8;
        font-size: 0.85rem;
        line-height: 1.5;
    }

    /* Quick action buttons */
    .quick-actions {
        display: flex;
        gap: 1rem;
        justify-content: center;
        flex-wrap: wrap;
        margin-top: 2rem;
    }

    /* Chat messages styling */
    .stChatMessage {
        background: transparent !important;
        border-radius: 12px;
        margin: 0.5rem 0;
    }

    div[data-testid="stChatMessageContent"] {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1rem 1.25rem !important;
    }

    /* User message styling */
    .stChatMessage[data-testid="chat-message-user"] div[data-testid="stChatMessageContent"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border: none;
    }

    /* Code blocks in chat */
    .stChatMessage code {
        font-family: 'JetBrains Mono', monospace;
        background: rgba(0, 0, 0, 0.3);
        padding: 0.2rem 0.4rem;
        border-radius: 4px;
    }

    .stChatMessage pre {
        background: #0f172a !important;
        border: 1px solid #334155;
        border-radius: 8px;
    }

    /* Chat input styling */
    .stChatInputContainer {
        border-top: 1px solid #334155;
        padding-top: 1rem;
        background: transparent;
    }

    div[data-testid="stChatInput"] {
        background: #1e293b;
        border: 2px solid #334155;
        border-radius: 12px;
        transition: border-color 0.3s ease;
    }

    div[data-testid="stChatInput"]:focus-within {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.2);
    }

    div[data-testid="stChatInput"] textarea {
        color: #f8fafc;
    }

    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }

    .stButton > button[kind="secondary"] {
        background: transparent;
        border: 1px solid #667eea;
        color: #667eea;
        box-shadow: none;
    }

    .stButton > button[kind="secondary"]:hover {
        background: rgba(102, 126, 234, 0.1);
    }

    /* Divider */
    .custom-divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, #334155, transparent);
        margin: 2rem 0;
    }

    /* Section headers */
    .section-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1rem;
    }

    .section-header h3 {
        color: #f8fafc;
        font-size: 1rem;
        font-weight: 600;
        margin: 0;
    }

    /* Spinner customization */
    .stSpinner > div {
        border-color: #667eea transparent transparent transparent;
    }

    /* Warning/Error styling */
    .stAlert {
        border-radius: 10px;
        border: none;
    }

    /* Scrollbar styling */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }

    ::-webkit-scrollbar-track {
        background: #0f172a;
    }

    ::-webkit-scrollbar-thumb {
        background: #334155;
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: #475569;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_context" not in st.session_state:
    st.session_state.conversation_context = []
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None

# Sidebar
with st.sidebar:
    # Sidebar header
    st.markdown(
        """
        <div class="sidebar-header">
            <div class="sidebar-logo">&lt;/&gt;</div>
            <p class="sidebar-title">Code Reviewer</p>
            <p class="sidebar-subtitle">AI-Powered Assistant</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Connection status
    st.markdown(
        '<div class="section-header"><h3>Connection Status</h3></div>',
        unsafe_allow_html=True,
    )

    if client:
        st.markdown(
            """
            <div class="status-indicator status-connected">
                <span class="status-dot connected"></span>
                <span style="color: #10b981; font-weight: 500;">Cohere API Connected</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="status-indicator status-disconnected">
                <span class="status-dot disconnected"></span>
                <span style="color: #ef4444; font-weight: 500;">Not Connected</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("Configure API key in .env file")

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

    # Conversation stats
    if st.session_state.messages:
        msg_count = len(st.session_state.messages)
        st.markdown(
            f"""
            <div class="stats-badge">
                <div class="stats-number">{msg_count}</div>
                <div class="stats-label">Messages</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Clear conversation button
    if st.button("Clear Conversation", type="secondary", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_context = []
        st.rerun()

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

    # Quick Actions section
    st.markdown(
        '<div class="section-header"><h3>Quick Actions</h3></div>',
        unsafe_allow_html=True,
    )

    if st.button("Show Architecture", use_container_width=True, key="sidebar_arch"):
        st.session_state.pending_query = "Provide a detailed overview of the system architecture. Explain the main components, how they interact with each other, the data flow between modules, and the overall design patterns used in this codebase."
        st.rerun()

    if st.button("Find Bugs or Issues", use_container_width=True, key="sidebar_bugs"):
        st.session_state.pending_query = "Analyze the codebase for potential bugs, issues, or areas of concern. Look for common problems like error handling gaps, edge cases, potential memory leaks, performance bottlenecks, security vulnerabilities, and code quality issues. Provide specific recommendations for fixes."
        st.rerun()

    if st.button("Explain Workflow", use_container_width=True, key="sidebar_workflow"):
        st.session_state.pending_query = "Explain the complete workflow of this application. Walk me through how a user request is processed from start to finish, including the RAG pipeline, code indexing, search mechanisms, and response generation. Include the key functions and their roles."
        st.rerun()

    st.markdown('<div class="custom-divider"></div>', unsafe_allow_html=True)

    # About section
    st.markdown(
        '<div class="section-header"><h3>About</h3></div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Intelligent code assistance powered by RAG technology. "
        "Search, understand, and improve your codebase with AI."
    )

# Main content area
# Header
st.markdown(
    """
    <div class="main-header">
        <h1>&lt;/&gt; Code Reviewer</h1>
        <p>Intelligent code search and assistance powered by RAG technology</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Welcome section (shown when no messages)
if not st.session_state.messages:
    st.markdown(
        """
        <div class="welcome-section">
            <div class="welcome-icon">&#129302;</div>
            <h2 class="welcome-title">How can I help you today?</h2>
            <p class="welcome-subtitle">
                Ask me anything about your codebase. I can explain code, suggest improvements, 
                help debug issues, and more.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Feature cards
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">&#128269;</div>
                <div class="feature-title">Smart Search</div>
                <div class="feature-desc">
                    Find relevant code snippets instantly using semantic search across your entire codebase.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">&#128161;</div>
                <div class="feature-title">Code Insights</div>
                <div class="feature-desc">
                    Get detailed explanations and understand complex code patterns with AI-powered analysis.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="feature-card">
                <div class="feature-icon">&#128736;</div>
                <div class="feature-title">Debug Assist</div>
                <div class="feature-desc">
                    Identify issues and get actionable suggestions to fix bugs and improve performance.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and "error" in message["content"].lower():
            st.error(message["content"])
        else:
            st.markdown(message["content"])

# Client validation
if not client:
    st.warning(
        "Cohere client not available. Please configure your API key to use the assistant."
    )
    st.stop()

# Process pending query from quick start buttons
if st.session_state.pending_query:
    prompt = st.session_state.pending_query
    st.session_state.pending_query = None  # Clear it immediately
    
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.conversation_context.append(f"User: {prompt}")

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()

        with st.spinner("Analyzing codebase..."):
            try:
                response = execute_rag_flow(prompt)

                if response.startswith("Error:") or "error occurred" in response.lower():
                    message_placeholder.error(response)
                else:
                    message_placeholder.markdown(response)

                full_response = response

            except Exception as e:
                error_message = f"Unexpected error: {str(e)}"
                logger.error(f"Streamlit error: {error_message}")
                message_placeholder.error(error_message)
                full_response = error_message

        # Add assistant response to session
        st.session_state.messages.append(
            {"role": "assistant", "content": full_response}
        )
        st.session_state.conversation_context.append(
            f"Assistant: {full_response[:200]}..."
        )

        # Keep conversation context manageable
        if len(st.session_state.conversation_context) > 20:
            st.session_state.conversation_context = (
                st.session_state.conversation_context[-20:]
            )

# Chat input
if prompt := st.chat_input("Ask me anything about your code...", disabled=not client):
    # Validate input
    if not prompt.strip():
        st.warning("Please enter a valid question.")
        st.stop()

    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.conversation_context.append(f"User: {prompt}")

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        message_placeholder = st.empty()

        with st.spinner("Analyzing codebase..."):
            try:
                response = execute_rag_flow(prompt)

                if response.startswith("Error:") or "error occurred" in response.lower():
                    message_placeholder.error(response)
                else:
                    message_placeholder.markdown(response)

                full_response = response

            except Exception as e:
                error_message = f"Unexpected error: {str(e)}"
                logger.error(f"Streamlit error: {error_message}")
                message_placeholder.error(error_message)
                full_response = error_message

        # Add assistant response to session
        st.session_state.messages.append(
            {"role": "assistant", "content": full_response}
        )
        st.session_state.conversation_context.append(
            f"Assistant: {full_response[:200]}..."
        )

        # Keep conversation context manageable
        if len(st.session_state.conversation_context) > 20:
            st.session_state.conversation_context = (
                st.session_state.conversation_context[-20:]
            )
