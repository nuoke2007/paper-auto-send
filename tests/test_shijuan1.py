import unittest
from datetime import date
from unittest.mock import Mock

from paper_auto_send.academic import keywords_for_date
from paper_auto_send.sources import SourceAccessError, _scan_shijuan1, source_definitions


class Shijuan1Tests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 15)
        self.source = source_definitions(keywords_for_date(self.today))[-1]

    def test_scans_real_listing_shape_and_follows_only_public_second_page(self):
        robots = "User-agent: *\nDisallow: /plus/search.php\n"
        category = (
            '<a href="/a/sjsx1/123.html">2024-2025学年苏教版小学一年级数学上册期末复习卷</a>'
            '<a href="/a/sjsx1/124.html">2024-2025人教版一年级数学上册试卷</a>'
            '<a href="/a/sjsx1/list_112_2.html">2</a>'
            '<a href="/plus/search.php">search</a>'
        )
        def get(url, source):
            if url.endswith("/robots.txt"):
                return robots, url
            if "/a/sjsx1/" in url:
                return category, url
            return '<p>暂无数据</p>', url
        fetcher = Mock()
        fetcher.get.side_effect = get
        papers, success = _scan_shijuan1(self.source, self.today, fetcher)
        self.assertTrue(success)
        self.assertTrue(papers)
        self.assertEqual({paper["link"] for paper in papers}, {"https://www.shijuan1.com/a/sjsx1/123.html"})
        self.assertTrue(any("list_112_2.html" in call.args[0] for call in fetcher.get.call_args_list))
        self.assertFalse(any("/plus/search.php" in call.args[0] for call in fetcher.get.call_args_list))

    def test_robots_denial_and_access_failure_are_not_success(self):
        fetcher = Mock()
        fetcher.get.return_value = ("User-agent: *\nDisallow: /a/\n", "https://www.shijuan1.com/robots.txt")
        self.assertEqual(_scan_shijuan1(self.source, self.today, fetcher), ([], False))
        self.assertEqual(fetcher.get.call_count, 1)
        fetcher.get.side_effect = SourceAccessError("403")
        self.assertEqual(_scan_shijuan1(self.source, self.today, fetcher), ([], False))
        fetcher.get.side_effect = None
        fetcher.get.return_value = ("<html>verification required</html>", "https://www.shijuan1.com/robots.txt")
        self.assertEqual(_scan_shijuan1(self.source, self.today, fetcher), ([], False))

    def test_future_grade_categories_follow_academic_year(self):
        source = source_definitions(keywords_for_date(date(2027, 9, 1)))[-1]
        self.assertTrue(all("/a/" in url and "2/" in url for url in source.entry_urls))
