import streamlit as st
from rag import process_urls, generate_answer

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="IntelliRetrieve",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "url_count": 3,
    "answer": None,
    "sources": None,
    "processed": False,
    "processing_urls": []
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #0B1120;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

.main-title {
    font-size: 44px;
    font-weight: 800;
    color: #60A5FA;
    letter-spacing: -1px;
}

.subtitle {
    color: #94A3B8;
    font-size: 16px;
    margin-top: -8px;
}

.section-card {
    background: linear-gradient(145deg, #172554, #172033);
    padding: 22px;
    border-radius: 16px;
    border: 1px solid #263B5C;
    margin-bottom: 18px;
}

.section-heading {
    color: #E2E8F0;
    font-size: 23px;
    font-weight: 700;
    margin-bottom: 8px;
}

.section-description {
    color: #94A3B8;
    font-size: 14px;
    margin-bottom: 18px;
}

.answer-card {
    background: #172033;
    border: 1px solid #2563EB;
    border-left: 5px solid #3B82F6;
    padding: 22px;
    border-radius: 12px;
    color: #E2E8F0;
    margin-top: 15px;
}

.footer-container {
    background: linear-gradient(135deg, #172554, #1E3A8A, #312E81);
    padding: 30px 20px;
    border-radius: 16px;
    text-align: center;
    margin-top: 35px;
    border: 1px solid #334155;
}

.footer-title {
    color: #93C5FD;
    font-size: 27px;
    font-weight: 800;
}

.footer-text {
    color: #CBD5E1;
    font-size: 14px;
}

.footer-link {
    display: inline-block;
    background: #0F172A;
    color: #93C5FD !important;
    padding: 10px 22px;
    border-radius: 25px;
    text-decoration: none !important;
    border: 1px solid #475569;
    margin-top: 8px;
}

.footer-link:hover {
    background: #2563EB;
    color: white !important;
}

div.stButton > button {
    border-radius: 9px;
    font-weight: 600;
    min-height: 43px;
}

div[data-testid="stTextInput"] input {
    border-radius: 9px;
}

div[data-testid="stTextArea"] textarea {
    border-radius: 10px;
}

hr {
    border-color: #263449;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# HEADER
# ==================================================

st.markdown(
    '<div class="main-title">🧠 IntelliRetrieve</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Extract. Retrieve. Understand. '
    'An Intelligent Web-Based RAG System.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==================================================
# MAIN TWO-COLUMN LAYOUT
# ==================================================

left_col, right_col = st.columns(
    [0.9, 1.5],
    gap="large"
)


# ==================================================
# LEFT PANEL - WEBSITE KNOWLEDGE BASE
# ==================================================

with left_col:

    st.markdown(
        '<div class="section-heading">🌐 Knowledge Sources</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-description">'
        'Add website URLs to create your knowledge base.'
        '</div>',
        unsafe_allow_html=True
    )

    # Dynamic URL inputs

    urls = []

    for i in range(st.session_state.url_count):

        url = st.text_input(
            f"Website URL {i + 1}",
            placeholder="https://example.com/article",
            key=f"website_url_{i}"
        )

        urls.append(url.strip())

    # Add and remove URL buttons

    col_add, col_remove = st.columns(2)

    with col_add:

        if st.button(
            "➕ Add URL",
            use_container_width=True
        ):

            if st.session_state.url_count < 10:
                st.session_state.url_count += 1

            st.rerun()

    with col_remove:

        if st.button(
            "➖ Remove URL",
            use_container_width=True
        ):

            if st.session_state.url_count > 1:
                st.session_state.url_count -= 1

            st.rerun()

    st.caption("You can add up to 10 website URLs.")

    st.divider()

    # Process websites

    process_button = st.button(
        "🚀 Process Websites",
        type="primary",
        use_container_width=True
    )

    if process_button:

        valid_urls = [url for url in urls if url]

        if not valid_urls:

            st.warning("Please enter at least one website URL.")

        elif any(
            not url.startswith(("http://", "https://"))
            for url in valid_urls
        ):

            st.error("Please enter valid URLs beginning with http:// or https://.")

        else:

            try:

                st.session_state.processed = False
                st.session_state.answer = None
                st.session_state.sources = None

                st.markdown("### ⚙️ Processing Status")

                progress_bar = st.progress(0)
                status_placeholder = st.empty()

                for step, message in enumerate(
                    process_urls(valid_urls),
                    start=1
                ):

                    status_placeholder.info(message)

                    progress_bar.progress(
                        min(step / 9, 1.0)
                    )

                progress_bar.progress(1.0)

                status_placeholder.success(
                    "Knowledge base created successfully! ✅"
                )

                st.session_state.processed = True
                st.session_state.processing_urls = valid_urls

                st.success(
                    f"Successfully processed {len(valid_urls)} website(s)."
                )

            except Exception as e:

                st.error(f"Processing failed: {str(e)}")


# ==================================================
# RIGHT PANEL - QUESTION AND ANSWER
# ==================================================

with right_col:

    st.markdown(
        '<div class="section-heading">💬 Ask IntelliRetrieve</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-description">'
        'Ask questions and receive AI-generated answers '
        'based on your website content.'
        '</div>',
        unsafe_allow_html=True
    )

    query = st.text_area(
        "Your Question",
        placeholder=(
            "Ask anything about the information "
            "extracted from your websites..."
        ),
        height=130
    )

    generate_button = st.button(
        "🔍 Generate Answer",
        type="primary",
        use_container_width=True
    )

    # Generate answer

    if generate_button:

        if not query.strip():

            st.warning("Please enter a question.")

        else:

            try:

                with st.spinner(
                    "Searching knowledge base and generating answer..."
                ):

                    answer, sources = generate_answer(query)

                st.session_state.answer = answer
                st.session_state.sources = sources

            except RuntimeError as e:

                st.warning(str(e))

            except Exception as e:

                st.error(f"Unable to generate answer: {str(e)}")


    # ==================================================
    # GENERATED ANSWER
    # ==================================================

    if st.session_state.answer:

        st.divider()

        st.markdown("### 📝 Generated Answer")

        st.markdown(
            st.session_state.answer
        )

        # Sources

        st.markdown("### 🔗 Reference Sources")

        if st.session_state.sources:

            for source in st.session_state.sources.split("\n"):

                if source.strip():

                    st.markdown(f"- {source.strip()}")

        else:

            st.info("No reference sources were returned.")


# ---------------- FINAL FOOTER ----------------

st.divider()

st.markdown(
    "<h4 style='text-align:center;'>🧠 IntelliRetrieve</h4>",
    unsafe_allow_html=True
)

st.markdown(
    """
    <div style="text-align:center;">
        <b>👨‍💻 Developed by Aman Lamje</b>
        &nbsp; | &nbsp;
        <a href="https://github.com/aman66757"
           target="_blank">
           ⚡ GitHub: aman66757
        </a>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center; color:gray; font-size:12px;'>"
    "LangChain · ChromaDB · HuggingFace · Groq · Streamlit"
    "</p>",
    unsafe_allow_html=True
)

st.caption("© 2026 IntelliRetrieve")