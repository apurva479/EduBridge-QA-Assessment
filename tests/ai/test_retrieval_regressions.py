"""Regression cases discovered by probing relevant lesson questions."""

import pytest
from fastapi.testclient import TestClient

from ai.service import COURSE_ID, Reply

pytestmark = [pytest.mark.ai, pytest.mark.local]


def ask(assistant: TestClient, question: str, session: str | None = None) -> Reply:
    response = assistant.post(
        "/ask", json={"question": question, "courseId": COURSE_ID, "sessionId": session}
    )
    assert response.status_code == 200
    return Reply.model_validate(response.json())


def test_named_example_returns_example(assistant: TestClient) -> None:
    reply = ask(assistant, "Give me an example of decision table testing.")
    assert not reply.refused
    assert "membership and coupon validity" in reply.answer


def test_polite_followup_resolves_session_topic(assistant: TestClient) -> None:
    session = "regression-polite-followup"
    assert not ask(assistant, "What is boundary value analysis?", session).refused
    reply = ask(assistant, "Could you show me an example of it?", session)
    assert not reply.refused
    assert "17, 18 and 19" in reply.answer


def test_course_term_alias_is_grounded(assistant: TestClient) -> None:
    reply = ask(assistant, "How do boundary values work?")
    assert not reply.refused
    assert "edges of ordered partitions" in reply.answer
    assert reply.citations[0].lessonId == "design"
