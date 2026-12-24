import json
from json import dumps, loads
from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from priorauth.llm import FakeProvider, LLMGateway
from priorauth.policy import PolicyDocument, PolicyExplorer

QUESTIONS = [
    ("How many weeks of conservative therapy are required?", "conservative-care"),
    ("What happens if there are red flags?", "red-flags"),
    ("Does the ordering clinician have to sign the order?", "physician-order"),
    ("Where should the clinical findings and prior treatment be documented?", "supporting-records"),
    ("Should the referring physician explain a change in diagnosis?", "management-impact"),
    ("Can a repeat lumbar MRI support a more definitive decision?", "repeat-imaging"),
    ("What if a lumbar CT is inconclusive?", "additional-imaging"),
    ("What if there is a new bladder dysfunction?", "red-flags"),
    ("Are MRI abnormalities sufficient on their own?", "supporting-records"),
    ("What if treatment choices will not change?", "management-impact"),
    ("What is the appeal deadline?", None),
    ("Which fax number should I use to send the physician order?", None),
    ("What are the knee MRI requirements?", None),
    ("Is contrast allowed?", None),
    ("What is the copay for this MRI?", None),
]


def _reference(explorer: PolicyExplorer) -> PolicyDocument:
    return next(document for document in explorer.documents if document.policy_id == "L34220")


@pytest.mark.parametrize(
    ("question", "section_id"),
    [
        *QUESTIONS,
        ("Who can request the scan and must they date it?", "physician-order"),
        ("How long must nonsurgical care have failed before imaging?", "conservative-care"),
        ("Does a new loss of bladder control count as a red flag?", "red-flags"),
        ("Can I get approval without an exam or signed order?", None),
        ("What is the turnaround time for reviewing the physician order?", None),
        ("Which records justify both an MRI and a CT?", "additional-imaging"),
    ],
)
def test_reference_corpus_questions(settings, audit, question: str, section_id: str | None) -> None:
    explorer = PolicyExplorer(LLMGateway(FakeProvider(), settings, audit))
    document = _reference(explorer)
    result = explorer.answer(document, question)
    if section_id is None:
        assert not result.citations
        assert result.message and "supporting passage" in result.message
    else:
        (citation,) = result.citations
        expected = next(section for section in document.sections if section.id == section_id)
        assert citation.chunk_id == f"{document.policy_id}:{document.revision}:{section_id}"
        assert citation.passage == expected.text
        assert citation.locator == expected.locator
        assert citation.source_url == document.source_url


@pytest.mark.parametrize("invalid", ["source", "fabricated", "fragment"])
def test_model_answer_must_be_grounded_in_retrieved_sentences(
    settings, audit, invalid: str
) -> None:
    question, section_id = QUESTIONS[0]
    fake = FakeProvider()
    explorer = PolicyExplorer(LLMGateway(fake, settings, audit), use_model=True)
    document = _reference(explorer)
    section = next(section for section in document.sections if section.id == section_id)
    chunk_id = f"{document.policy_id}:{document.revision}:{section_id}"
    bad_answer = {
        "source": {"sentence_ids": ["S99"]},
        "fabricated": {"sentence_ids": ["S1"], "answer": "Conservative care is optional."},
        "fragment": {"sentence_ids": ["at least four weeks."]},
    }
    fake.reply = json.dumps(bad_answer[invalid])
    result = explorer.answer(document, question)
    assert not result.citations
    assert result.message and "supporting passage" in result.message
    assert result.model_status == "invalid"

    fake.reply = json.dumps({"sentence_ids": ["S1"]})
    result = explorer.answer(document, question)
    assert result.citations[0].chunk_id == chunk_id
    assert result.extracts[0].quote == section.text
    assert result.model_status == "answered"


def test_explicit_abstention_is_distinct_from_no_retrieval(settings, audit) -> None:
    fake = FakeProvider(reply='{"sentence_ids": []}')
    explorer = PolicyExplorer(LLMGateway(fake, settings, audit), use_model=True)
    document = _reference(explorer)

    no_evidence = explorer.answer(document, "Which portal accepts the imaging request?")
    assert no_evidence.model_status is None
    assert not fake.calls

    withheld = explorer.answer(document, "How long is a signed imaging order valid?")
    assert withheld.retrieved and not withheld.extracts
    assert withheld.model_status == "abstained"
    assert len(fake.calls) == 1


@pytest.mark.parametrize(
    ("policy_id", "question", "expected"),
    [
        (
            "L34220",
            "What does the chart need to say about both MRI and CT, and how should the "
            "referring physician document the potential impact on treatment?",
            {"additional-imaging", "management-impact"},
        ),
        (
            "AETNA-0236",
            "What conservative management duration does the bulletin list before imaging?",
            {"radiculopathy", "degenerative"},
        ),
        (
            "AETNA-0157",
            "What are the preparatory program timing and session count, and what areas should its "
            "sessions address?",
            {"program", "program-components"},
        ),
    ],
)
def test_compound_search_sends_all_needed_passages(
    settings, audit, policy_id: str, question: str, expected: set[str]
) -> None:
    fake = FakeProvider(reply='{"sentence_ids": []}')
    explorer = PolicyExplorer(LLMGateway(fake, settings, audit), use_model=True)
    document = next(doc for doc in explorer.documents if doc.policy_id == policy_id)
    result = explorer.answer(document, question)

    assert result.model_status == "abstained"
    (messages,) = fake.calls
    sentences = loads(messages[1].content)["sentences"]
    assert {c.chunk_id for c in result.retrieved}.issuperset(
        f"{policy_id}:{document.revision}:{s}" for s in expected
    )
    assert len(result.retrieved) <= 3
    assert all(any(s in c.passage for c in result.retrieved) for s in sentences.values())


def test_question_with_identifier_never_reaches_provider(settings, audit) -> None:
    fake = FakeProvider()
    explorer = PolicyExplorer(LLMGateway(fake, settings, audit), use_model=True)
    result = explorer.answer(_reference(explorer), "Is the order signed? MRN: 00A12345")
    assert result.message and "Remove identifiers" in result.message
    assert not fake.calls
    assert not audit.path.exists()


@pytest.mark.parametrize(
    ("preset_id", "section_ids"),
    [
        ("order", ("physician-order",)),
        ("records", ("supporting-records",)),
        ("therapy", ("conservative-care",)),
        ("exceptions", ("red-flags",)),
        ("clinical-rationale", ("management-impact",)),
        ("prior-imaging", ("repeat-imaging", "additional-imaging")),
    ],
)
def test_preset_retrieves_expected_sources(
    settings, audit, preset_id: str, section_ids: tuple[str, ...]
) -> None:
    explorer = PolicyExplorer(LLMGateway(FakeProvider(), settings, audit))
    document = _reference(explorer)
    answer = explorer.answer_preset(document, preset_id)
    assert answer.message is None
    assert {citation.chunk_id for citation in answer.retrieved}.issuperset(
        f"L34220:{document.revision}:{section_id}" for section_id in section_ids
    )
    assert len(answer.retrieved) <= 3


def test_unavailable_preset_does_not_fall_back_to_question_search(settings, audit) -> None:
    fake = FakeProvider()
    explorer = PolicyExplorer(LLMGateway(fake, settings, audit), use_model=True)
    document = _reference(explorer)
    answer = explorer.answer_preset(document, "What does the policy say about a signed order?")
    assert not answer.citations
    assert answer.message and "unavailable" in answer.message
    assert not fake.calls


@pytest.mark.parametrize(
    ("policy_id", "preset_ids"),
    [
        ("AETNA-0236", ("radiculopathy", "degenerative", "neurologic", "post-surgery")),
        ("AETNA-0660", ("function", "radiographs", "conservative-care", "exception")),
        ("AETNA-0004", ("attended", "home-test", "home-device", "repeat-test")),
        ("AETNA-0157", ("bmi", "program", "program-components", "assessment")),
    ],
)
def test_commercial_presets_retrieve_expected_passage_in_scope(
    settings, audit, policy_id: str, preset_ids: tuple[str, ...]
) -> None:
    explorer = PolicyExplorer(LLMGateway(FakeProvider(), settings, audit))
    document = next(doc for doc in explorer.documents if doc.policy_id == policy_id)
    assert tuple(preset.id for preset in document.presets) == preset_ids
    for preset_id in preset_ids:
        answer = explorer.answer_preset(document, preset_id)
        assert answer.retrieved[0].chunk_id == f"{policy_id}:{document.revision}:{preset_id}"
        assert all(citation.source_url == document.source_url for citation in answer.retrieved)


def test_policy_ui_retrieves_then_calls_model_once_on_demand(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("PA_LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("PA_DEFAULT_MODEL", "test-model")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("PA_AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    sent = []

    def fake_post(url, *, headers, json, timeout):
        payload = loads(json["messages"][1]["content"])
        sent.append(payload)
        reply = dumps({"sentence_ids": [next(iter(payload["sentences"]))]})
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": reply}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run()
    assert not app.exception
    assert app.selectbox[0].value is None
    assert set(app.selectbox[0].options) == {
        "Bariatric surgery",
        "Lumbar spine MRI",
        "Polysomnography (sleep study)",
        "Total knee arthroplasty",
    }
    app.selectbox[0].set_value("Lumbar spine MRI").run()
    assert app.selectbox[1].options == ["Aetna", "Medicare (Noridian)"]
    app.selectbox[1].set_value("Medicare (Noridian)").run()
    assert not app.text_input
    assert len(app.selectbox[2].options) == 6
    assert not app.expander
    app.selectbox[2].set_value("therapy").run()
    assert not sent
    app.button[0].click().run()
    assert not app.exception
    assert len(sent) == 1
    assert sent[0]["question"] == "What does the policy require for conservative treatment?"
    assert "at least four weeks" in sent[0]["sentences"]["S1"]
    retrieval, source = app.expander
    assert "Retrieved passages" in retrieval.label
    assert "Conservative management" in source.label
    assert "at least four weeks" in source.markdown[0].value
    assert "ver=40" in app.get("link_button")[0].proto.url

    app.run()
    assert not app.exception
    assert len(sent) == 1

    app.selectbox[1].set_value("Aetna").run()
    assert not app.expander
    app.selectbox[2].set_value("radiculopathy").run()
    app.button[0].click().run()
    assert not app.exception
    assert len(sent) == 2
    assert "six weeks" in sent[1]["sentences"]["S1"]
    assert all("at least four weeks" not in sentence for sentence in sent[1]["sentences"].values())
    assert "six weeks" in app.expander[1].markdown[0].value

    app.selectbox[0].set_value("Bariatric surgery").run()
    assert app.selectbox[1].options == ["Aetna"]
    assert not app.expander
    assert len(sent) == 2
