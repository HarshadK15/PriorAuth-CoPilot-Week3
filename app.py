"""Local coordinator interface for PriorAuth Copilot."""

import streamlit as st

from priorauth.config import Settings
from priorauth.llm import build_gateway
from priorauth.policy import PolicyDocument, PolicyExplorer, load_policy_documents
from priorauth.review_ui import show_case_review


@st.cache_resource(hash_funcs={PolicyDocument: lambda document: document.model_dump_json()})
def load_explorer(documents: tuple[PolicyDocument, ...]) -> PolicyExplorer:
    settings = Settings()
    return PolicyExplorer(
        build_gateway(settings),
        use_model=settings.llm_provider == "openrouter",
        documents=documents,
    )


def show_policy_explorer() -> None:
    st.title("Policy Explorer")
    st.write("Find documentation requirements for a selected policy.")

    try:
        explorer = load_explorer(load_policy_documents())
    except Exception:
        st.error("Policy Explorer couldn't start. Check your local configuration and policy files.")
        return
    if not explorer.documents:
        st.info("No policy excerpts are available.")
        return

    service_col, payer_col = st.columns(2)
    service = service_col.selectbox(
        "Service",
        sorted({doc.service for doc in explorer.documents}),
        index=None,
        placeholder="Choose a service",
    )
    if service is None:
        payer_col.selectbox("Payer", (), placeholder="Choose a service first", disabled=True)
        return
    service_documents = [doc for doc in explorer.documents if doc.service == service]
    payer = payer_col.selectbox(
        "Payer", sorted({doc.payer for doc in service_documents}), key=f"payer:{service}"
    )
    policies = [doc for doc in service_documents if doc.payer == payer]
    document = policies[0]
    if len(policies) > 1:
        document = st.selectbox(
            "Policy version", policies, format_func=lambda doc: f"{doc.policy_id} · {doc.revision}"
        )
    st.caption(
        f"{document.policy_id} · {document.revision_date_label} {document.revision}"
        f" · {document.jurisdiction}"
    )
    st.caption(document.notation)
    if not explorer.uses_model:
        st.caption("Offline preview · Shows retrieved policy passages without a model call.")

    questions = {preset.id: preset.question for preset in document.presets}
    if not questions:
        st.info("No policy checks are available for this revision.")
        st.link_button("Open original policy", str(document.source_url))
        return
    preset_id = st.selectbox(
        "Policy check",
        options=list(questions),
        format_func=questions.__getitem__,
        index=None,
        placeholder="Select a documentation question",
        key=f"policy_check:{document.scope}",
    )
    if preset_id is None:
        st.link_button("Open original policy", str(document.source_url))
        return
    scope = (*document.scope, preset_id)
    if st.button("Find requirements", type="primary"):
        st.session_state.pop("policy_result", None)
        try:
            with st.spinner("Finding relevant policy passages…"):
                st.session_state.policy_result = (
                    scope,
                    explorer.answer_preset(document, preset_id),
                )
        except Exception:
            st.error("The policy search could not finish. Please try again.")
    result = st.session_state.get("policy_result")
    if result is None or result[0] != scope:
        return
    answer = result[1]
    if answer.retrieved:
        with st.expander(f"Retrieved passages ({len(answer.retrieved)})"):
            for passage in answer.retrieved:
                st.write(passage.heading)
                st.caption(passage.locator)
                st.write(passage.passage)
    if answer.message:
        st.info(answer.message)
        return

    st.subheader("What the policy says")
    references = {c.chunk_id: i for i, c in enumerate(answer.citations, start=1)}
    for extract in answer.extracts:
        st.write(f"{extract.quote} [{references[extract.chunk_id]}]")
    for number, citation in enumerate(answer.citations, start=1):
        with st.expander(f"[{number}] {citation.heading}"):
            st.caption(citation.locator)
            st.write(citation.passage)
            st.link_button("Open original policy", str(citation.source_url))


def main() -> None:
    st.set_page_config(page_title="PriorAuth Copilot")
    page = st.sidebar.radio(
        "Workspace",
        ("Policy Explorer", "Case Review"),
        index=int("review" in st.query_params or st.query_params.get("workspace") == "case-review"),
        key="workspace",
    )
    if page == "Case Review":
        show_case_review()
    else:
        show_policy_explorer()


if __name__ == "__main__":
    main()
