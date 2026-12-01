"""Offline tests: no customer data, credentials, network or database required."""
import unittest
from unittest.mock import patch, MagicMock
from knowledge import SEEDS, normalize, split_chunks, fuse, tokens, law_record, answer_from_sources


class KnowledgeTests(unittest.TestCase):
    def test_validation_and_version(self):
        a = normalize(SEEDS[0])
        self.assertEqual(a["digest"], normalize(SEEDS[0])["digest"])
        self.assertNotEqual(a["digest"], normalize({**SEEDS[0], "body": "new body"})["digest"])
        with self.assertRaises(ValueError):
            normalize({**SEEDS[0], "source_url": "https://sonsain.com/knowledge/cases"})
        with self.assertRaises(ValueError):
            normalize({**SEEDS[0], "kind": "policy"})
        with self.assertRaises(ValueError):
            normalize({**SEEDS[0], "rights": "unknown"})

    def test_chunks(self):
        parts = split_chunks("0123456789"*4, size=10, overlap=3)
        self.assertTrue(all(len(p)<=10 for p in parts))
        self.assertEqual(parts[0][-3:], parts[1][:3])

    def test_korean_keywords(self):
        self.assertEqual(tokens("기왕증 기여도 기왕증 2006다49703"), ["기왕증", "기여도", "2006다49703"])

    def test_fusion_deduplicates(self):
        self.assertEqual([r["chunk_id"] for r in fuse([{"chunk_id":1},{"chunk_id":2}], [{"chunk_id":2},{"chunk_id":3}])], [2,1,3])

    def test_source_mapping(self):
        r = law_record({"PrecService":{"판례정보일련번호":123,"사건번호":"2006다123","법원명":"대법원","사건명":"보험금","판례내용":"<br>본문"}}, "123")
        self.assertEqual(r["source_key"], "court:2006다123")
        self.assertIn("본문", r["body"])
        with self.assertRaises(ValueError):
            law_record({"사건번호":"x", "판례내용":"abc", "판례정보일련번호":"999"}, "123")

    def test_no_sources_no_api(self):
        self.assertEqual(answer_from_sources("question", [])["source_ids"], [])

    @patch("openai.OpenAI")
    def test_citation_validation(self, mock):
        row = {"chunk_id":1, "title":"test", "body":"text", "metadata":{}, "effective_from":None, "effective_to":None}
        mock.return_value.responses.create.return_value.output_text = '{"answer":"bad","source_ids":[99]}'
        with self.assertRaises(ValueError):
            answer_from_sources("public question", [row])
        mock.return_value.responses.create.return_value.output_text = '{"answer":"[1] 참고","source_ids":[1]}'
        self.assertEqual(answer_from_sources("public question", [row])["source_ids"], [1])


if __name__ == "__main__":
    unittest.main()
