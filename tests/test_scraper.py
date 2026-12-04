import unittest
from datetime import date, timedelta
from unittest import mock

from scraper import api, ejobs, index
from scraper.config import company_config, scraper_config
from scraper.job_validator import validate_job, validate_jobs


class TestConfig(unittest.TestCase):
    def test_company_identity(self):
        self.assertEqual(company_config["id"], "2830353")
        self.assertEqual(company_config["company"], "AGROTEX SRL")
        self.assertEqual(company_config["location"], ["Carei"])
        self.assertEqual(company_config["career"], [])
        self.assertEqual(scraper_config["source"], "eJobs")

    def test_prefix_is_ejobs_job_url(self):
        self.assertTrue(
            scraper_config["jobDetailsPrefix"].startswith("https://www.ejobs.ro/user/locuri-de-munca/"))

    def test_scraper_file_points_to_template_workflow(self):
        self.assertTrue(scraper_config["scraperFile"].endswith("job-seeker-ro-spider.yml"))


class TestDateParsing(unittest.TestCase):
    def test_romanian_date(self):
        self.assertEqual(ejobs.published_date("29 noiembrie 2026"), "2026-11-29")

    def test_english_abbreviation(self):
        self.assertEqual(ejobs.published_date("29 Nov. 2026"), "2026-11-29")

    def test_invalid_date(self):
        self.assertIsNone(ejobs.published_date("fara data"))


def _card(title, slug, day):
    return (
        f'<li data-testid="b2c-job-card-{slug}"><div class="job-card">'
        f'<div class="job-card-content-top__date">{day}</div>'
        f'<a href="/user/locuri-de-munca/{slug}/123" '
        f'data-testid="b2c-job-card-title-link"><span>{title}</span></a></div></li>'
    )


def _page(*cards):
    return (
        '<html><head><link rel="canonical" '
        'href="https://www.ejobs.ro/company/societatea-comerciala-agrotex-s-r-l/239349">'
        '</head><body><div class="companies-show-top"></div>'
        + "".join(cards) + "</body></html>"
    )


class TestFindJobs(unittest.TestCase):
    def test_parses_active_cards(self):
        today = date.today()
        stamp = today.strftime("%d %b. %Y")
        body = _page(_card("Manager de zona", "manager-de-zona", stamp),
                     _card("Sofer", "sofer", stamp))
        with mock.patch.object(ejobs, "fetch_page", return_value=body):
            jobs = ejobs.find_jobs()
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0]["title"], "Manager de zona")
        self.assertEqual(jobs[0]["url"],
                         "https://www.ejobs.ro/user/locuri-de-munca/manager-de-zona/123")
        self.assertEqual(jobs[0]["date"], today.isoformat())

    def test_empty_company_page_is_readable(self):
        with mock.patch.object(ejobs, "fetch_page", return_value=_page()):
            self.assertEqual(ejobs.find_jobs(), [])

    def test_none_when_fetch_fails(self):
        with mock.patch.object(ejobs, "fetch_page", side_effect=OSError("offline")):
            self.assertIsNone(ejobs.find_jobs())

    def test_none_when_page_is_not_the_company(self):
        with mock.patch.object(ejobs, "fetch_page", return_value="<html>captcha</html>"):
            self.assertIsNone(ejobs.find_jobs())

    def test_skips_old_cards(self):
        old = (date.today() - timedelta(days=200)).strftime("%d %b. %Y")
        body = _page(_card("Vechi", "vechi", old))
        with mock.patch.object(ejobs, "fetch_page", return_value=body):
            self.assertEqual(ejobs.find_jobs(), [])


class TestValidation(unittest.TestCase):
    TODAY = date(2026, 12, 4)

    def test_accepts_valid_job(self):
        job, reason = validate_job({
            "title": "Manager de zona",
            "url": "https://www.ejobs.ro/user/locuri-de-munca/manager-de-zona/1",
            "date": "2026-11-29",
        }, today=self.TODAY)
        self.assertIsNone(reason)
        self.assertEqual(job["cif"], "2830353")
        self.assertEqual(job["company"], "AGROTEX SRL")
        self.assertEqual(job["location"], ["Carei"])

    def test_rejects_url_outside_source(self):
        _, reason = validate_job({
            "title": "X", "url": "https://example.com/job/1", "date": "2026-11-29",
        }, today=self.TODAY)
        self.assertIn("afara sursei", reason or "")

    def test_rejects_empty_title(self):
        _, reason = validate_job({
            "title": "  ",
            "url": "https://www.ejobs.ro/user/locuri-de-munca/x/1",
            "date": "2026-11-29",
        }, today=self.TODAY)
        self.assertIn("titlu", reason or "")

    def test_rejects_old_date(self):
        _, reason = validate_job({
            "title": "X",
            "url": "https://www.ejobs.ro/user/locuri-de-munca/x/1",
            "date": "2026-05-01",
        }, today=self.TODAY)
        self.assertIn("expirata", (reason or "").replace("ă", "a"))

    def test_rejected_jobs_do_not_replace_source(self):
        accepted, rejected = validate_jobs([{
            "title": "X", "url": "https://example.com/job/1", "date": "2026-11-29",
        }], today=self.TODAY)
        self.assertEqual(accepted, [])
        self.assertEqual(len(rejected), 1)


class TestMapping(unittest.TestCase):
    def test_company_document_has_no_career(self):
        doc = index.company_document("2026-12-04T10:00:00Z")
        self.assertEqual(doc["id"], "2830353")
        self.assertEqual(doc["career"], [])
        self.assertEqual(doc["website"], [])
        self.assertTrue(doc["scraperFile"].endswith("job-seeker-ro-spider.yml"))

    def test_map_to_job(self):
        job = index.map_to_job({
            "title": "Sofer",
            "url": "https://www.ejobs.ro/user/locuri-de-munca/sofer/1",
            "date": "2026-11-29",
        }, "2026-12-04T10:00:00Z")
        self.assertEqual(job["cif"], "2830353")
        self.assertEqual(job["status"], "scraped")


class TestCleanup(unittest.TestCase):
    def test_only_our_prefix(self):
        existing = [
            {"url": "https://www.ejobs.ro/user/locuri-de-munca/vechi/1"},
            {"url": "https://example.com/job/1"},
        ]
        stale = api.stale_urls(existing, set(), scraper_config["jobDetailsPrefix"])
        self.assertEqual(stale, [existing[0]["url"]])


if __name__ == "__main__":
    unittest.main()
