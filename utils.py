import requests
import feedparser
import anthropic
from datetime import datetime
from typing import Optional


ARXIV_API_URL = "https://export.arxiv.org/api/query"

ARXIV_CATEGORIES = {
    "전체": "",
    "컴퓨터 과학 (CS)": "cs",
    "수학 (Math)": "math",
    "물리학 (Physics)": "physics",
    "통계학 (Statistics)": "stat",
    "전기공학 (EESS)": "eess",
    "경제학 (Economics)": "econ",
    "생물학 (q-bio)": "q-bio",
}

CS_SUBCATEGORIES = {
    "전체 CS": "cs",
    "AI / 인공지능": "cs.AI",
    "머신러닝": "cs.LG",
    "컴퓨터 비전": "cs.CV",
    "자연어 처리": "cs.CL",
    "로보틱스": "cs.RO",
    "신경망": "cs.NE",
    "분산 컴퓨팅": "cs.DC",
    "소프트웨어 공학": "cs.SE",
    "데이터베이스": "cs.DB",
}


def search_papers(
    query: str,
    category: str = "",
    max_results: int = 10,
    sort_by: str = "relevance",
) -> list[dict]:
    """Search papers using arXiv API."""
    search_query = query.strip()
    if category:
        if search_query:
            search_query = f"cat:{category} AND all:{search_query}"
        else:
            search_query = f"cat:{category}"

    sort_order_map = {
        "relevance": ("relevance", "descending"),
        "newest": ("submittedDate", "descending"),
        "oldest": ("submittedDate", "ascending"),
    }
    sort_by_val, sort_order = sort_order_map.get(sort_by, ("relevance", "descending"))

    params = {
        "search_query": search_query,
        "start": 0,
        "max_results": max_results,
        "sortBy": sort_by_val,
        "sortOrder": sort_order,
    }

    try:
        response = requests.get(ARXIV_API_URL, params=params, timeout=15)
        response.raise_for_status()
        feed = feedparser.parse(response.text)

        papers = []
        for entry in feed.entries:
            paper = _parse_entry(entry)
            papers.append(paper)

        return papers

    except requests.RequestException as e:
        raise RuntimeError(f"arXiv API 요청 실패: {e}")


def _parse_entry(entry) -> dict:
    """Parse a single arXiv feed entry into a dict."""
    authors = [a.get("name", "") for a in entry.get("authors", [])]

    published = entry.get("published", "")
    try:
        pub_date = datetime.strptime(published[:10], "%Y-%m-%d")
        pub_str = pub_date.strftime("%Y년 %m월 %d일")
        pub_year = pub_date.year
    except (ValueError, TypeError):
        pub_str = published[:10] if published else "날짜 없음"
        pub_year = None

    categories = [tag.get("term", "") for tag in entry.get("tags", [])]
    primary_category = categories[0] if categories else ""

    arxiv_id = entry.get("id", "").split("/abs/")[-1]
    pdf_url = f"https://arxiv.org/pdf/{arxiv_id}"

    return {
        "id": arxiv_id,
        "title": entry.get("title", "제목 없음").replace("\n", " ").strip(),
        "authors": authors,
        "abstract": entry.get("summary", "초록 없음").replace("\n", " ").strip(),
        "published": pub_str,
        "pub_year": pub_year,
        "categories": categories,
        "primary_category": primary_category,
        "arxiv_url": entry.get("link", ""),
        "pdf_url": pdf_url,
    }


def summarize_paper(paper: dict, api_key: str, language: str = "korean") -> str:
    """Summarize a paper using Claude API."""
    client = anthropic.Anthropic(api_key=api_key)

    lang_instruction = (
        "한국어로 답변해 주세요." if language == "korean" else "Please respond in English."
    )

    prompt = f"""다음 논문을 분석하고 요약해 주세요.

제목: {paper['title']}
저자: {', '.join(paper['authors'][:5])}
카테고리: {paper['primary_category']}
발행일: {paper['published']}

초록:
{paper['abstract']}

{lang_instruction}

다음 형식으로 구조화된 요약을 작성해 주세요:

**핵심 주제**
이 논문이 다루는 핵심 문제나 주제를 1-2문장으로 설명해 주세요.

**주요 기여점**
- 이 연구의 새로운 기여점이나 혁신적인 내용을 3-5개 항목으로 나열해 주세요.

**방법론**
사용된 접근 방식, 알고리즘, 또는 실험 방법을 간략히 설명해 주세요.

**주요 결과**
연구의 핵심 결과나 발견을 요약해 주세요.

**의의 및 활용**
이 연구가 해당 분야에 미치는 영향이나 실제 적용 가능성을 설명해 주세요."""

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    return message.content[0].text


def get_paper_by_id(arxiv_id: str) -> Optional[dict]:
    """Fetch a specific paper by arXiv ID."""
    params = {
        "id_list": arxiv_id,
        "max_results": 1,
    }
    try:
        response = requests.get(ARXIV_API_URL, params=params, timeout=15)
        response.raise_for_status()
        feed = feedparser.parse(response.text)
        if feed.entries:
            return _parse_entry(feed.entries[0])
        return None
    except requests.RequestException:
        return None
