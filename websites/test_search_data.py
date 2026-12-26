from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from websites import tasks
from websites.models import Keyword, Website


class FakeGoogle:
    """Stands in for Google. An answer that is an exception is raised."""

    def __init__(self, keywords='["Task Manager", "api"]', embedding=(3.0, 4.0)):
        self.keywords, self.embedding, self.asked = keywords, embedding, []
        self.models = self

    def embed_content(self, model, contents, config):
        self.asked.append(model)
        if isinstance(self.embedding, Exception):
            raise self.embedding
        return SimpleNamespace(embeddings=[SimpleNamespace(values=list(self.embedding) + [0.0] * 766)])

    def generate_content(self, model, contents, config):
        self.asked.append(model)
        if isinstance(self.keywords, Exception):
            raise self.keywords
        return SimpleNamespace(text=self.keywords)


class SearchDataTest(TestCase):
    def setUp(self):
        self.site = Website.objects.create(url="example.com", name="Example", description="A test.")

    def make(self, google, site=None):
        with mock.patch.object(tasks, "_get_client", return_value=google):
            return tasks.generate_website_embedding((site or self.site).id)

    def words(self):
        return set(self.site.keywords.values_list("token", flat=True))

    def test_good_answer_fills_both_parts(self):
        self.assertEqual(list(Website.objects.missing_search_data()), [self.site])
        with self.assertNoLogs("websites.tasks", "ERROR"):
            self.assertEqual(self.make(FakeGoogle())["failed"], [])
        self.site.refresh_from_db()
        self.assertAlmostEqual(self.site.embedding[0], 0.6, places=5)
        self.assertEqual(self.words(), {"task_manager", "task", "manager", "api"})
        self.assertFalse(Website.objects.missing_search_data().exists())

    @override_settings(GEMINI_TEXT_MODEL="another-model")
    def test_model_comes_from_the_setting(self):
        google = FakeGoogle()
        self.make(google)
        self.assertEqual(google.asked, ["gemini-embedding-001", "another-model"])

    def test_missing_model_shows_in_one_line_and_marks_the_website(self):
        google = FakeGoogle(keywords=RuntimeError("404 NOT_FOUND\nThis model is no longer available"))
        with self.assertLogs("websites.tasks", "ERROR") as log:
            self.assertEqual(self.make(google)["failed"], ["keywords"])
        self.assertEqual(len(log.output), 1)
        self.assertNotIn("\n", log.output[0])
        self.assertIn(f"no keywords for website {self.site.id}", log.output[0])
        self.assertIn("404 NOT_FOUND", log.output[0])
        self.site.refresh_from_db()
        self.assertIsNotNone(self.site.embedding)
        self.assertEqual(list(Website.objects.missing_search_data()), [self.site])

    def test_failed_embedding_does_not_cost_the_keywords(self):
        with self.assertLogs("websites.tasks", "ERROR"):
            self.assertEqual(self.make(FakeGoogle(embedding=RuntimeError("503")))["failed"], ["embedding"])
        self.assertIn("api", self.words())
        # Many keywords, but the website is listed once
        self.assertEqual(list(Website.objects.missing_search_data()), [self.site])

    def test_useless_answers_are_errors_and_keep_the_old_keywords(self):
        self.make(FakeGoogle())
        for answer in (None, "", "no list", "[]", "{}", '["!"]'):
            with self.subTest(answer=answer), self.assertLogs("websites.tasks", "ERROR"):
                self.assertEqual(self.make(FakeGoogle(keywords=answer))["failed"], ["keywords"])
            self.assertIn("api", self.words())

    def test_too_long_keyword_is_left_out(self):
        self.make(FakeGoogle(keywords='["%s", "good"]' % ("x" * 200)))
        self.assertEqual(self.words(), {"good"})

    def command(self, google, *args):
        out = StringIO()
        with mock.patch.object(tasks, "_get_client", return_value=google), mock.patch("time.sleep") as sleep:
            try:
                call_command("fill_search_data", *args, stdout=out)
            finally:
                self.sleeps = sleep.call_count
        return out.getvalue()

    def test_command_only_counts_without_run(self):
        google = FakeGoogle()
        self.assertIn("missing search data: 1", self.command(google))
        self.assertEqual(google.asked, [])

    def test_command_does_only_the_missing_ones_with_pauses(self):
        self.make(FakeGoogle())
        for n in range(3):
            Website.objects.create(url=f"new{n}.com", name="New")
        google = FakeGoogle()
        self.assertIn("Done: 3, failed: 0", self.command(google, "--run"))
        self.assertEqual((len(google.asked), self.sleeps), (6, 2))
        self.assertIn("missing search data: 0", self.command(google))

    def test_command_respects_the_limit_and_stops_after_failures(self):
        for n in range(5):
            Website.objects.create(url=f"new{n}.com", name="New")
        google = FakeGoogle(keywords=RuntimeError("404"))
        with self.assertLogs("websites.tasks", "ERROR"), self.assertRaisesMessage(CommandError, "Stopped after 3"):
            self.command(google, "--run")
        self.assertEqual(len(google.asked), 6)
        self.assertIn("Done: 2", self.command(FakeGoogle(), "--run", "--limit", "2"))
        self.assertEqual(Keyword.objects.get(token="api").websites.count(), 2)
