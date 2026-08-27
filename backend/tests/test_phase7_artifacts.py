"""
Phase 7 tests: Ship 30 for 30 Skill and HTML/Markdown Artifact Generation and Persistence.
Validates:
1. Ship30Skill generates structured, high-impact essays (~1,250 words format, hook, pillars, takeaway) strictly grounded in transcripts.
2. ArtifactSkill generates clean HTML and Markdown artifacts with XSS script stripping and safe structure.
3. Artifacts table persistence (artifact_id, session_id, message_id, type, content, created_at).
4. REST API endpoints for creating, retrieving, and session-listing artifacts.
5. End-to-end integration with ChatAPIService auto-persisting artifacts.
"""
import os
import unittest
from unittest.mock import MagicMock

from backend.agent.orchestrator import AgentOrchestrator
from backend.agent.router import AgentRouter
from backend.agent.skills import ArtifactSkill, Ship30Skill
from backend.api.router import APIRouter
from backend.api.schemas import CreateArtifactRequest, SendMessageRequest
from backend.api.service import ChatAPIService
from backend.db.connection import DatabaseConnection
from backend.db.migrations import apply_migrations
from backend.db.repository import TranscriptRepository
from backend.llm.provider import DeterministicSynthesisProvider
from backend.models.agent_models import RouteType
from backend.models.models import TranscriptChunk, TranscriptDocument
from backend.retrieval.embedder import DeterministicEmbedder
from backend.retrieval.retriever import Retriever


class TestShip30AndArtifactGeneration(unittest.TestCase):
    def setUp(self):
        # In-memory database with migrations (includes artifacts table)
        self.db = DatabaseConnection(":memory:")
        apply_migrations(self.db)
        self.repository = TranscriptRepository(self.db)
        self.embedder = DeterministicEmbedder()
        self.retriever = Retriever(
            repository=self.repository,
            embedder=self.embedder,
            top_k=5,
            relevance_threshold=0.01,
        )
        self.llm = DeterministicSynthesisProvider()
        self.router = AgentRouter()


        # Seed sample transcript data
        doc = TranscriptDocument(
            document_id="doc_plg_1",
            episode_id="ep-101",
            episode_title="Mastering Product-Led Growth and Retention",
            guest="Elena Verna",
            source_url="https://www.lennysnewsletter.com/p/elena-verna-plg",
            raw_content="Elena Verna: PLG is not a go-to-market strategy alone, it is a company-wide operational alignment. Acquisition without retention is just expensive vanity.",
            cleaned_content="Elena Verna: PLG is not a go-to-market strategy alone, it is a company-wide operational alignment. Acquisition without retention is just expensive vanity.",
            content_hash="hash_plg_1",
        )
        self.repository.upsert_document(doc)


        chunk1 = TranscriptChunk(
            chunk_id="chk_plg_1",
            document_id="doc_plg_1",
            episode_id="ep-101",
            episode_title="Mastering Product-Led Growth and Retention",
            guest="Elena Verna",
            source_url="https://www.lennysnewsletter.com/p/elena-verna-plg",
            chunk_index=0,
            content="Elena Verna: PLG is not a go-to-market strategy alone, it is a company-wide operational alignment. Acquisition without retention is just expensive vanity.",
            embedding=self.embedder.embed_text("Elena Verna: PLG is not a go-to-market strategy alone, it is a company-wide operational alignment. Acquisition without retention is just expensive vanity."),
            token_count=35,
            metadata={"guest": "Elena Verna", "episode_title": "Mastering Product-Led Growth and Retention"},
        )
        self.repository.insert_chunks([chunk1])


    # -------------------------------------------------------------
    # PART A: Ship 30 for 30 Skill Tests
    # -------------------------------------------------------------

    def test_ship30_skill_generation_grounded(self):
        skill = Ship30Skill(retriever=self.retriever, llm=self.llm)
        response = skill.execute(query="Write a Ship 30 atomic essay on PLG and retention")

        self.assertEqual(response.route, RouteType.SHIP30)
        self.assertTrue(response.grounded)
        self.assertEqual(response.artifact_type, "markdown")
        self.assertGreater(len(response.sources), 0)

        essay = response.content
        # Check writing principles: Hook, Narrative Headings, Bullets, Bold emphasis, Practical Takeaway, Conclusion
        self.assertTrue(essay.startswith("# The Growth Blueprint:"), "Must have strong title")
        self.assertIn("Pillar 1: Elena Verna", essay, "Must contain structured headings and guest attribution")
        self.assertIn("- **Core Principle:**", essay, "Must contain bullet points with bold emphasis")
        self.assertIn("## Practical Playbook & Frameworks", essay, "Must contain specific practical takeaway")
        self.assertIn("## The Core Takeaway", essay, "Must contain useful memorable conclusion")
        self.assertIn("Elena Verna", essay, "Must be grounded in retrieved transcript evidence")

    def test_ship30_skill_empty_retrieval(self):
        # Create retriever with high relevance threshold to simulate empty retrieval
        empty_retriever = Retriever(repository=self.repository, embedder=self.embedder, relevance_threshold=0.99)
        skill = Ship30Skill(retriever=empty_retriever, llm=self.llm)
        response = skill.execute(query="Quantum chromodynamics in particle physics")
        self.assertFalse(response.grounded)
        self.assertIn("insufficient evidence", response.content.lower())


    # -------------------------------------------------------------
    # PART B: Artifact Skill (HTML & Markdown) Tests
    # -------------------------------------------------------------

    def test_artifact_skill_html_generation_and_sanitization(self):
        skill = ArtifactSkill(retriever=self.retriever, llm=self.llm)
        response = skill.execute(
            query="Generate an HTML card component comparing PLG vs Sales-Led Growth",
            target_format="html",
        )

        self.assertEqual(response.route, RouteType.ARTIFACT)
        self.assertTrue(response.grounded)
        self.assertEqual(response.artifact_type, "html")
        self.assertIn("<div", response.content)
        self.assertNotIn("<script>", response.content.lower(), "Must strip script tags for safe rendering")

    def test_artifact_skill_markdown_generation(self):
        skill = ArtifactSkill(retriever=self.retriever, llm=self.llm)
        response = skill.execute(
            query="Export as markdown table of PLG takeaways",
            target_format="markdown",
        )

        self.assertEqual(response.route, RouteType.ARTIFACT)
        self.assertEqual(response.artifact_type, "markdown")
        self.assertTrue(response.grounded)

    # -------------------------------------------------------------
    # PART C: Database Persistence Tests for Artifacts
    # -------------------------------------------------------------

    def test_artifact_repository_persistence_and_retrieval(self):
        # 1. Create session and message
        session = self.repository.create_session("sess-art-1", "Artifact Test Session")
        user_msg = self.repository.create_message("msg-u-1", "sess-art-1", "user", "Generate HTML card")
        asst_msg = self.repository.create_message("msg-a-1", "sess-art-1", "assistant", "<div class='card'>Content</div>")

        # 2. Persist artifact
        artifact = self.repository.create_artifact(
            artifact_id="art-100",
            session_id="sess-art-1",
            message_id="msg-a-1",
            artifact_type="html",
            content="<div class='lenny-artifact'>Elena Verna PLG Card</div>",
        )

        self.assertEqual(artifact.artifact_id, "art-100")
        self.assertEqual(artifact.session_id, "sess-art-1")
        self.assertEqual(artifact.message_id, "msg-a-1")
        self.assertEqual(artifact.type, "html")

        # 3. Retrieve single artifact
        fetched = self.repository.get_artifact("art-100")
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.artifact_id, "art-100")
        self.assertEqual(fetched.content, "<div class='lenny-artifact'>Elena Verna PLG Card</div>")

        # 4. Retrieve session artifacts
        session_arts = self.repository.get_artifacts_by_session_id("sess-art-1")
        self.assertEqual(len(session_arts), 1)
        self.assertEqual(session_arts[0].artifact_id, "art-100")

        # 5. Retrieve by message id
        msg_art = self.repository.get_artifact_by_message_id("msg-a-1")
        self.assertIsNotNone(msg_art)
        self.assertEqual(msg_art.artifact_id, "art-100")

    def test_session_cascade_deletes_artifacts(self):
        self.repository.create_session("sess-del", "Delete Session")
        self.repository.create_message("msg-del-1", "sess-del", "user", "Prompt")
        self.repository.create_message("msg-del-2", "sess-del", "assistant", "Answer")
        self.repository.create_artifact("art-del-1", "sess-del", "msg-del-2", "markdown", "# Title")

        self.assertIsNotNone(self.repository.get_artifact("art-del-1"))
        self.repository.delete_session("sess-del")
        self.assertIsNone(self.repository.get_artifact("art-del-1"), "Deleting session must delete associated artifacts")

    # -------------------------------------------------------------
    # PART D: API Endpoints for Artifacts (POST /api/artifacts, GET /api/artifacts/{id}, GET /api/sessions/{id}/artifacts)
    # -------------------------------------------------------------

    def test_api_artifact_endpoints_and_auto_persistence(self):
        service = ChatAPIService(db=self.db)
        router = APIRouter(service=service)


        # 1. Send Ship 30 message via API -> auto-creates message and artifact
        status, session = router.dispatch("POST", "/api/sessions", body={"title": "PLG Ship30 Chat"})
        session_id = session["session_id"]

        status, asst_msg = router.dispatch(
            "POST",
            f"/api/sessions/{session_id}/messages",
            body={
                "content": "Write a Ship 30 atomic essay about PLG retention",
                "provider": "deterministic",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(asst_msg["route"], "ship30")
        self.assertTrue(asst_msg["grounded"])

        # 2. Verify artifact was auto-persisted for this session
        status, art_list = router.dispatch("GET", f"/api/sessions/{session_id}/artifacts")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(art_list["total"], 1)
        art = art_list["artifacts"][0]
        self.assertEqual(art["session_id"], session_id)
        self.assertEqual(art["type"], "markdown")

        # 3. Retrieve single artifact via GET /api/artifacts/{artifact_id}
        art_id = art["artifact_id"]
        status, fetched_art = router.dispatch("GET", f"/api/artifacts/{art_id}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched_art["artifact_id"], art_id)
        self.assertIn("Elena Verna", fetched_art["content"])

        # 4. Explicitly create artifact via POST /api/artifacts
        status, custom_art = router.dispatch(
            "POST",
            "/api/artifacts",
            body={
                "session_id": session_id,
                "message_id": asst_msg["message_id"],
                "type": "html",
                "content": "<div class='custom'>Custom HTML artifact</div>",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(custom_art["type"], "html")


if __name__ == "__main__":
    unittest.main()
