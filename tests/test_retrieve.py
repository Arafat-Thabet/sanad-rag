import tempfile
import unittest
from pathlib import Path

from sanad_rag.index import DocumentIndex, default_docs_dir, project_root, run_eval


class RetrieveTests(unittest.TestCase):
    def test_known_questions_hit_expected_files(self) -> None:
        docs_dir = default_docs_dir()
        self.assertTrue(docs_dir.is_dir(), "مجلد data/docs مطلوب")

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite3"
            index = DocumentIndex(db_path=db_path)
            stats = index.build(docs_dir=docs_dir)
            self.assertGreater(stats["chunks"], 0)

            report = run_eval(
                questions_path=project_root() / "eval" / "questions.json",
                db_path=db_path,
            )
            self.assertGreaterEqual(
                report["accuracy"],
                0.85,
                msg=f"دقة منخفضة: {report['correct']}/{report['total']}",
            )

    def test_annual_leave_question(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite3"
            index = DocumentIndex(db_path=db_path)
            index.build(docs_dir=default_docs_dir())
            hits = index.search("كم يوم إجازة سنوية؟", top_k=1)
            self.assertEqual(hits[0]["source_file"], "اجازات-سنوية.md")


if __name__ == "__main__":
    unittest.main()