import unittest

from sanad_rag.db import check_connection, get_database_url, has_index_data
from sanad_rag.index import build_index, default_docs_dir, project_root, run_eval
from sanad_rag.messages import NO_MATCH_MESSAGE
from sanad_rag.query import NoMatchError, ask, retrieve_relevant
from sanad_rag.storage import init_storage


def _postgres_available() -> bool:
    try:
        url = get_database_url(for_tests=True)
    except RuntimeError:
        return False
    return check_connection(url)


@unittest.skipUnless(_postgres_available(), "PostgreSQL not configured (DATABASE_URL)")
class RetrieveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.database_url = get_database_url(for_tests=True)
        init_storage(cls.database_url, recreate_table=True)

    def test_known_questions_hit_expected_files(self) -> None:
        docs_dir = default_docs_dir()
        self.assertTrue(docs_dir.is_dir(), "data/docs is required")

        stats = build_index(docs_dir=docs_dir, database_url=self.database_url)
        self.assertGreater(stats["chunks"], 0)
        self.assertTrue(has_index_data(self.database_url))

        report = run_eval(
            questions_path=project_root() / "eval" / "questions.json",
            database_url=self.database_url,
        )
        self.assertEqual(
            report["correct"],
            report["total"],
            msg=f"Eval failures: {report['correct']}/{report['total']}",
        )

    def test_annual_leave_question(self) -> None:
        build_index(docs_dir=default_docs_dir(), database_url=self.database_url)
        docs = retrieve_relevant("كم يوم إجازة سنوية؟", top_k=1, database_url=self.database_url)
        self.assertEqual(str(docs[0].meta.get("source_file")), "اجازات-سنوية.md")

    def test_out_of_scope_question_returns_no_hits(self) -> None:
        build_index(docs_dir=default_docs_dir(), database_url=self.database_url)
        docs = retrieve_relevant("ما عاصمة فرنسا؟", top_k=1, database_url=self.database_url)
        self.assertEqual(docs, [])

    def test_insult_query_returns_no_hits(self) -> None:
        build_index(docs_dir=default_docs_dir(), database_url=self.database_url)
        docs = retrieve_relevant("يا حمار", top_k=1, database_url=self.database_url)
        self.assertEqual(docs, [])
        with self.assertRaises(NoMatchError):
            ask("يا حمار", database_url=self.database_url)
        self.assertIn("سياسات الشركة", NO_MATCH_MESSAGE)


if __name__ == "__main__":
    unittest.main()