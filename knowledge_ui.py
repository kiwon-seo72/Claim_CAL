"""Streamlit public knowledge workspace. Customer documents are never passed here."""
import os
from datetime import date
import streamlit as st
import knowledge as kb

LABELS = {"court_case": "법원 판례", "decision": "분쟁조정", "law": "법령", "policy": "보험약관"}


def _show_source(row):
    meta = row["metadata"]
    st.write("**" + row["title"] + "**")
    st.caption(f"{LABELS[row['kind']]} · 근거 #{row['chunk_id']} · " +
               ("자체 검토 요약 (원문 확인 필요)" if meta.get("text_kind") == "reviewed_summary" else "출처 본문 발췌"))
    if row["kind"] == "policy":
        st.caption(f"{meta.get('insurer', '')} / {meta.get('product_name', '')} / {meta.get('rider_name', '')} / "
                   f"{row['effective_from']} ~ {row['effective_to'] or '종료일 미확인'}")
    st.text(row["body"])
    st.link_button("출처 원문 열기", row["source_url"])


def render(case_id=None):
    st.subheader("판례 · 약관 지식 검색")
    st.caption("공식 원천자료 및 이용허락 자료만 사용합니다. 손사인 자동 수집은 하지 않습니다.")
    try:
        kb.initialize()
        ready = kb.vector_ready()
    except Exception:
        st.error("지식 DB 초기화에 실패했습니다. PostgreSQL 연결과 권한을 확인하세요.")
        return

    scope = str(case_id or "general")
    with st.form("kb_search_" + scope):
        query = st.text_input("공개 지식 검색어", placeholder="예: 상해보험 기왕증 기여도 감액", max_chars=300)
        kind_label = st.selectbox("자료 유형", ["전체"] + list(LABELS.values()))
        use_date = st.checkbox("가입 시점으로 약관 필터링")
        as_of = st.date_input("계약 가입일 (약관 검색 시)", value=date.today(), min_value=date(1900, 1, 1), max_value=date.today())
        st.caption("가입일을 지정하지 않으면 약관 검색 결과는 적용 여부가 확인되지 않은 참고자료입니다.")
        use_api = st.checkbox("AI 근거 요약 / 의미 검색 사용 (공개·비식별 검색어와 공개 근거를 OpenAI에 전송하는 데 동의)")
        st.caption("고객명, 사건 당사자 정보, 진료기록 또는 개인정보를 검색어에 입력하지 마세요. 케이스 정보는 자동 전송하지 않습니다.")
        submitted = st.form_submit_button("근거 검색", type="primary")

    key = "kb_result_" + scope
    if submitted:
        if len(query.strip()) < 2:
            st.warning("검색어를 두 글자 이상 입력하세요.")
            st.session_state.pop(key, None)
        else:
            try:
                kind = next((k for k,v in LABELS.items() if v == kind_label), None)
                date_filter = as_of.isoformat() if use_date else None
                with st.spinner("근거 검색 중..."):
                    lexical = kb.lexical_search(query, kind, date_filter)
                    semantic = []
                    warning = None
                    if use_api and os.getenv("OPENAI_API_KEY") and ready:
                        try:
                            semantic = kb.vector_search(query, kind, date_filter)
                        except Exception:
                            warning = "의미 검색을 사용할 수 없어 키워드 검색 결과를 표시합니다."
                    elif use_api and not ready:
                        warning = "벡터 인덱스가 아직 준비되지 않았습니다. 키워드 검색으로 진행합니다."
                    rows = kb.fuse(lexical, semantic)
                    answer = None
                    if use_api and os.getenv("OPENAI_API_KEY") and rows:
                        try:
                            answer = kb.answer_from_sources(query, rows)
                        except Exception:
                            warning = "AI 요약을 검증하지 못했습니다. 원문 검색 결과를 확인하세요."
                    elif use_api and not os.getenv("OPENAI_API_KEY"):
                        warning = "AI 연계가 설정되지 않아 검색 결과만 표시합니다."
                    st.session_state[key] = {"rows": rows, "answer": answer, "warning": warning,
                                             "date_filter": date_filter}
            except Exception:
                st.session_state.pop(key, None)
                st.error("검색에 실패했습니다. 관리자에게 DB 상태를 확인해 주세요.")

    state = st.session_state.get(key)
    if not state:
        return
    if state["warning"]:
        st.warning(state["warning"])
    if state["answer"]:
        st.subheader("AI 근거 검토 (참고)")
        st.text(state["answer"]["answer"])
        st.caption("참조 근거: " + ", ".join("#" + str(i) for i in state["answer"]["source_ids"]))
    rows = state["rows"]
    st.write(f"검색 근거 {len(rows)}개")
    if not rows:
        st.info("일치하는 근거가 없습니다. 검색어를 바꾸거나 공개 근거를 추가하세요.")
    for row in rows:
        with st.container(border=True):
            _show_source(row)
            if row["kind"] == "policy":
                st.warning("가입일 필터는 적용 가능성을 확정하지 않습니다. 실제 계약의 상품·특약·개정 버전을 대조하세요.")
            if case_id is not None:
                if st.button("현재 케이스 근거로 연결", key=f"kb_attach_{scope}_{row['chunk_id']}"):
                    try:
                        kb.attach_reference(case_id, row["chunk_id"])
                        st.success("케이스에 연결했습니다.")
                    except Exception:
                        st.error("근거 연결 실패")


def render_references(case_id):
    st.subheader("연결된 판례 · 약관 근거")
    try:
        kb.initialize()
        rows = kb.case_references(case_id)
    except Exception:
        st.warning("지식 근거 DB를 조회할 수 없습니다.")
        return
    if not rows:
        st.caption("연결된 근거가 없습니다. 지식 검색 메뉴에서 근거를 연결할 수 있습니다.")
    for r in rows:
        with st.expander(f"{r['title']} · 근거 #{r['chunk_id']}"):
            _show_source(r)
