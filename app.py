import streamlit as st
from utils import (
    search_papers,
    summarize_paper,
    ARXIV_CATEGORIES,
    CS_SUBCATEGORIES,
)

# ─── 페이지 설정 ──────────────────────────────────────────────
st.set_page_config(
    page_title="논문 검색 & 요약",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS 스타일 ───────────────────────────────────────────────
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.2rem;
    }
    .subtitle {
        color: #6b7280;
        font-size: 1rem;
        margin-bottom: 1.5rem;
    }
    .paper-card {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        margin-bottom: 1rem;
        transition: box-shadow 0.2s;
    }
    .paper-card:hover {
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.15);
        border-color: #667eea;
    }
    .paper-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 0.3rem;
    }
    .paper-meta {
        font-size: 0.82rem;
        color: #6b7280;
        margin-bottom: 0.5rem;
    }
    .category-badge {
        background: #ede9fe;
        color: #7c3aed;
        padding: 2px 8px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
        margin-right: 4px;
    }
    .summary-box {
        background: #f0fdf4;
        border-left: 4px solid #22c55e;
        border-radius: 0 8px 8px 0;
        padding: 1rem 1.2rem;
        margin-top: 0.8rem;
    }
    .stButton > button {
        border-radius: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─── 세션 상태 초기화 ──────────────────────────────────────────
if "papers" not in st.session_state:
    st.session_state.papers = []
if "summaries" not in st.session_state:
    st.session_state.summaries = {}
if "selected_paper" not in st.session_state:
    st.session_state.selected_paper = None
if "search_done" not in st.session_state:
    st.session_state.search_done = False


# ─── 사이드바 ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ 설정")

    st.markdown("### 🔑 Claude API 키")
    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="AI 요약 기능을 사용하려면 Claude API 키가 필요합니다.",
    )

    st.markdown("---")
    st.markdown("### 🔍 검색 옵션")

    category_label = st.selectbox(
        "분야",
        options=list(ARXIV_CATEGORIES.keys()),
        index=0,
    )
    selected_category = ARXIV_CATEGORIES[category_label]

    if selected_category == "cs":
        sub_label = st.selectbox(
            "CS 세부 분야",
            options=list(CS_SUBCATEGORIES.keys()),
        )
        selected_category = CS_SUBCATEGORIES[sub_label]

    sort_option = st.selectbox(
        "정렬 기준",
        options=["relevance", "newest", "oldest"],
        format_func=lambda x: {"relevance": "관련도순", "newest": "최신순", "oldest": "오래된순"}[x],
    )

    max_results = st.slider("검색 결과 수", min_value=5, max_value=50, value=10, step=5)

    st.markdown("---")
    st.markdown("### 🌐 요약 언어")
    summary_lang = st.radio(
        "요약 언어",
        options=["korean", "english"],
        format_func=lambda x: "한국어" if x == "korean" else "English",
        horizontal=True,
    )

    st.markdown("---")
    st.markdown(
        """
        <div style='font-size:0.78rem; color:#9ca3af;'>
        📡 논문 데이터: <b>arXiv API</b><br>
        🤖 AI 요약: <b>Claude API</b><br>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─── 메인 영역 ────────────────────────────────────────────────
st.markdown('<div class="main-title">📚 논문 검색 & AI 요약</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">arXiv 논문을 검색하고 Claude AI로 핵심 내용을 요약해 드립니다.</div>',
    unsafe_allow_html=True,
)

# ─── 검색 입력 ────────────────────────────────────────────────
col_input, col_btn = st.columns([5, 1])
with col_input:
    query = st.text_input(
        "검색어",
        placeholder="예: transformer attention mechanism, diffusion model, LLM fine-tuning ...",
        label_visibility="collapsed",
    )
with col_btn:
    search_clicked = st.button("검색", type="primary", use_container_width=True)

# ─── 검색 실행 ────────────────────────────────────────────────
if search_clicked:
    if not query.strip() and not selected_category:
        st.warning("검색어 또는 분야를 선택해 주세요.")
    else:
        with st.spinner("논문을 검색하는 중..."):
            try:
                papers = search_papers(
                    query=query,
                    category=selected_category,
                    max_results=max_results,
                    sort_by=sort_option,
                )
                st.session_state.papers = papers
                st.session_state.summaries = {}
                st.session_state.selected_paper = None
                st.session_state.search_done = True
            except Exception as e:
                st.error(f"검색 중 오류가 발생했습니다: {e}")

# ─── 검색 결과 ────────────────────────────────────────────────
if st.session_state.search_done:
    papers = st.session_state.papers

    if not papers:
        st.info("검색 결과가 없습니다. 다른 검색어를 시도해 보세요.")
    else:
        st.markdown(f"**{len(papers)}개의 논문**을 찾았습니다.")
        st.markdown("---")

        # 논문 목록 렌더링
        for i, paper in enumerate(papers):
            with st.container():
                st.markdown(
                    f"""
                    <div class="paper-card">
                        <div class="paper-title">{i+1}. {paper['title']}</div>
                        <div class="paper-meta">
                            👤 {', '.join(paper['authors'][:3])}{'외' if len(paper['authors']) > 3 else ''}
                            &nbsp;|&nbsp; 📅 {paper['published']}
                        </div>
                        <span class="category-badge">{paper['primary_category']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with st.expander("초록 보기 / 상세 정보"):
                    st.markdown(f"**초록**\n\n{paper['abstract']}")
                    st.markdown("---")

                    col_a, col_b, col_c = st.columns([1, 1, 2])
                    with col_a:
                        st.markdown(f"[📄 arXiv 페이지]({paper['arxiv_url']})")
                    with col_b:
                        st.markdown(f"[📥 PDF 다운로드]({paper['pdf_url']})")

                    if paper["categories"]:
                        st.markdown(
                            "**카테고리:** "
                            + " ".join(
                                f'<span class="category-badge">{c}</span>'
                                for c in paper["categories"][:6]
                            ),
                            unsafe_allow_html=True,
                        )

                    st.markdown("---")

                    paper_key = paper["id"]

                    if paper_key in st.session_state.summaries:
                        st.markdown(
                            f'<div class="summary-box">\n\n🤖 **AI 요약**\n\n{st.session_state.summaries[paper_key]}\n</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        if not api_key:
                            st.info("AI 요약을 사용하려면 사이드바에 Claude API 키를 입력해 주세요.")
                        else:
                            if st.button(
                                "🤖 AI 요약 생성",
                                key=f"summarize_{paper_key}",
                                type="secondary",
                            ):
                                with st.spinner("AI가 논문을 분석하는 중..."):
                                    try:
                                        summary = summarize_paper(paper, api_key, summary_lang)
                                        st.session_state.summaries[paper_key] = summary
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"요약 생성 실패: {e}")

# ─── 초기 화면 (검색 전) ──────────────────────────────────────
if not st.session_state.search_done:
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
            <div style="text-align:center; padding:1.5rem; background:#f8fafc; border-radius:12px;">
                <div style="font-size:2rem;">🔍</div>
                <div style="font-weight:700; margin:0.5rem 0;">스마트 검색</div>
                <div style="color:#6b7280; font-size:0.88rem;">키워드, 저자명, 제목으로 arXiv 논문 검색</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div style="text-align:center; padding:1.5rem; background:#f8fafc; border-radius:12px;">
                <div style="font-size:2rem;">🤖</div>
                <div style="font-weight:700; margin:0.5rem 0;">AI 요약</div>
                <div style="color:#6b7280; font-size:0.88rem;">Claude AI가 논문 핵심 내용을 구조화하여 요약</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
            <div style="text-align:center; padding:1.5rem; background:#f8fafc; border-radius:12px;">
                <div style="font-size:2rem;">🌐</div>
                <div style="font-weight:700; margin:0.5rem 0;">다국어 지원</div>
                <div style="color:#6b7280; font-size:0.88rem;">요약 결과를 한국어 또는 영어로 선택 가능</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### 💡 검색 예시")
    example_queries = [
        "large language model",
        "diffusion model image generation",
        "transformer self-attention",
        "reinforcement learning from human feedback",
        "graph neural network",
        "quantum computing",
    ]
    cols = st.columns(3)
    for idx, eq in enumerate(example_queries):
        with cols[idx % 3]:
            if st.button(eq, key=f"example_{idx}", use_container_width=True):
                st.session_state["_example_query"] = eq
                st.rerun()

# 예시 쿼리 클릭 시 검색 실행
if "_example_query" in st.session_state:
    ex_q = st.session_state.pop("_example_query")
    with st.spinner("논문을 검색하는 중..."):
        try:
            papers = search_papers(
                query=ex_q,
                category=selected_category,
                max_results=max_results,
                sort_by=sort_option,
            )
            st.session_state.papers = papers
            st.session_state.summaries = {}
            st.session_state.search_done = True
            st.rerun()
        except Exception as e:
            st.error(f"검색 중 오류가 발생했습니다: {e}")
