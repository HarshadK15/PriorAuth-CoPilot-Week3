"""Run the Week 2 evaluation and print a Markdown report."""

import argparse
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from priorauth.config import Settings
from priorauth.llm import build_gateway
from priorauth.policy import PolicyAnswer, PolicyDocument, PolicyExplorer


class Question(BaseModel):
    id: str
    policy_id: str
    type: str
    question: str
    sections: list[str]
    expected: str


class Dataset(BaseModel):
    policies: dict[str, date] = Field(min_length=1)
    questions: list[Question] = Field(min_length=15, max_length=15)


def _cell(value: str) -> str:
    return value.replace("|", r"\|").replace("\n", " ")


@dataclass(frozen=True)
class CaseResult:
    question: Question
    policy: PolicyDocument
    answer: PolicyAnswer | None

    @property
    def retrieved(self) -> list[str]:
        prefix = f"{self.policy.policy_id}:{self.policy.revision}:"
        return (
            [c.chunk_id.removeprefix(prefix) for c in self.answer.retrieved] if self.answer else []
        )

    @property
    def outside_scope(self) -> bool:
        if self.answer is None:
            return False
        prefix = f"{self.policy.policy_id}:{self.policy.revision}:"
        valid_ids = {f"{prefix}{section.id}" for section in self.policy.sections}
        invalid_ids = any(
            item.chunk_id not in valid_ids
            for item in (*self.answer.retrieved, *self.answer.citations, *self.answer.extracts)
        )
        return invalid_ids or any(
            citation.source_url != self.policy.source_url
            for citation in (*self.answer.retrieved, *self.answer.citations)
        )

    @property
    def coverage(self) -> str:
        expected = set(self.question.sections)
        if not expected or self.answer is None or self.outside_scope:
            return ""
        if expected.issubset(self.retrieved):
            return "Complete"
        return "Partial" if expected.intersection(self.retrieved) else "Missed"

    def result_label(self, *, live: bool) -> str:
        if self.answer is None:
            return "Run error"
        if self.outside_scope:
            return "Out-of-scope source"
        if live:
            if self.answer.model_status == "invalid":
                return "Invalid model output"
            if self.answer.model_status == "abstained":
                return "Model abstained"
            if self.answer.model_status is None:
                return "No passage · model not called"
        if self.answer.extracts:
            return "Answered" if live else "Passage shown"
        return "Withheld" if live else "No passage shown"


@dataclass
class Scores:
    answerable: int = 0
    unsupported: int = 0
    hits: int = 0
    covered: int = 0
    withheld: int = 0
    errors: int = 0
    scope_failures: int = 0
    invalid_outputs: int = 0
    unsupported_model_calls: int = 0
    unsupported_model_abstentions: int = 0
    unsupported_no_call: int = 0

    @classmethod
    def tally(cls, rows: list[CaseResult]) -> "Scores":
        counts = cls()
        for row in rows:
            expected = set(row.question.sections)
            counts.answerable += bool(expected)
            counts.unsupported += not expected
            if row.answer is None:
                counts.errors += 1
            elif row.outside_scope:
                counts.scope_failures += 1
            else:
                if row.answer.model_status == "invalid":
                    counts.invalid_outputs += 1
                if not expected:
                    counts.unsupported_model_calls += row.answer.model_status is not None
                    counts.unsupported_model_abstentions += row.answer.model_status == "abstained"
                    counts.unsupported_no_call += row.answer.model_status is None
                    counts.withheld += (
                        row.answer.model_status != "invalid" and not row.answer.extracts
                    )
                    continue
                counts.hits += bool(expected.intersection(row.retrieved))
                counts.covered += expected.issubset(row.retrieved)
        return counts


def _resolve_policies(dataset: Dataset, explorer: PolicyExplorer) -> dict[str, PolicyDocument]:
    if len({q.id for q in dataset.questions}) != len(dataset.questions):
        raise ValueError("Evaluation question IDs must be unique.")
    if {q.policy_id for q in dataset.questions} != dataset.policies.keys():
        raise ValueError("Each question must select a pinned policy, and every pin must be used.")
    resolved = {}
    for policy_id, revision in dataset.policies.items():
        matches = [
            doc
            for doc in explorer.documents
            if (doc.policy_id, doc.revision) == (policy_id, revision)
        ]
        if len(matches) != 1:
            raise ValueError(f"Expected one policy for {policy_id} at {revision}.")
        resolved[policy_id] = matches[0]
    for question in dataset.questions:
        sections = {section.id for section in resolved[question.policy_id].sections}
        if not sections.issuperset(question.sections):
            raise ValueError(f"{question.id} expects a section outside its pinned policy.")
    return resolved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use the configured OpenRouter model.")
    parser.add_argument(
        "--dataset", type=Path, default=Path(__file__).with_name("week2_questions.json")
    )
    args = parser.parse_args()
    try:
        settings = (
            Settings(llm_provider="openrouter")
            if args.live
            else Settings(_env_file=None, llm_provider="fake")
        )
    except ValidationError:
        parser.error("--live requires a non-empty OPENROUTER_API_KEY and PA_DEFAULT_MODEL in .env")

    dataset = Dataset.model_validate_json(args.dataset.read_text(encoding="utf-8"))
    explorer = PolicyExplorer(build_gateway(settings), use_model=args.live)
    try:
        policies = _resolve_policies(dataset, explorer)
    except ValueError as exc:
        parser.error(str(exc))

    run = []
    for question in dataset.questions:
        document = policies[question.policy_id]
        try:
            result = explorer.answer(document, question.question)
        except Exception:
            result = None  # Do not surface provider request details in the report.
        run.append(CaseResult(question, document, result))
    scores = Scores.tally(run)

    print(f"# Week 2 evaluation: {'live model' if args.live else 'offline retrieval baseline'}")
    if args.live:
        print(f"\nConfigured model: `{settings.default_model}`.")
    else:
        print("\nOffline preview uses no model. Its returned passages are not generated answers.")
    print(f"\n- Retrieved at least one expected source: **{scores.hits}/{scores.answerable}**")
    print(f"- Retrieved all expected sources: **{scores.covered}/{scores.answerable}**")
    withheld = "answers withheld" if args.live else "passages withheld"
    print(f"- Unsupported questions with {withheld}: **{scores.withheld}/{scores.unsupported}**")
    print(f"- Questions with out-of-scope sources: **{scores.scope_failures}/{len(run)}**")
    print(f"- Run errors: **{scores.errors}/{len(run)}**")
    if args.live:
        print(f"- Invalid model responses rejected by validation: **{scores.invalid_outputs}**")
        print(
            "- Model abstentions when given passages for unsupported questions: "
            f"**{scores.unsupported_model_abstentions}/{scores.unsupported_model_calls}**"
        )
        print(
            f"- Unsupported questions stopped before a model call: **{scores.unsupported_no_call}**"
        )
    print("\n| Payer | Service | Policy and date | All required sources | Unsupported withheld |")
    print("|---|---|---|---:|---:|")
    for policy_id, policy in policies.items():
        breakdown = Scores.tally([row for row in run if row.question.policy_id == policy_id])
        print(
            f"| {policy.payer} | {policy.service} | {policy_id} · {policy.revision} | "
            f"{breakdown.covered}/{breakdown.answerable} | "
            f"{breakdown.withheld}/{breakdown.unsupported} |"
        )

    print("\n| ID | Policy | Type | Expected passages | Ranked retrieval | Coverage | Outcome |")
    print("|---|---|---|---|---|---|---|")
    for row in run:
        cells = (
            row.question.id,
            row.policy.policy_id,
            row.question.type,
            ", ".join(row.question.sections),
            ", ".join(row.retrieved),
            row.coverage,
            row.result_label(live=args.live),
        )
        print("| " + " | ".join(_cell(cell) or "—" for cell in cells) + " |")

    if args.live:
        print("\n## Answer review\n")
        print("Grade each row Pass, Partial, or Fail against its expected result.")
        print("Pass requires a relevant, complete answer that preserves conditions, or a correct")
        print("abstention. Partial means grounded but incomplete. Fail means wrong, unsupported,")
        print("missing when answerable, or a run error.")
        print("The app already verifies that returned sentences appear in their cited passage.")
        for row in run:
            question, result = row.question, row.answer
            print(f"\n### {question.id} · {row.policy.policy_id}")
            print(f"\n{question.question}\n\nExpected: {question.expected}")
            for extract in result.extracts if result else ():
                print(f"\n- `{extract.chunk_id.strip()}`: {extract.quote}")
            if not result or not result.extracts:
                print(f"\nObserved: {result.message if result else 'Run error'}")
            print("\nReviewer grade: pending.")


if __name__ == "__main__":
    main()
