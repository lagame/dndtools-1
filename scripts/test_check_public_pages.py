import unittest
from unittest.mock import MagicMock, patch

from check_public_pages import check_page


class PublicPageChecksTests(unittest.TestCase):
    @patch('check_public_pages.urlopen')
    def test_uses_public_https_host_and_get(self, open_url):
        response = MagicMock(status=200)
        response.read.return_value = 'Divindades'.encode('utf-8')
        open_url.return_value.__enter__.return_value = response
        self.assertEqual(check_page('/pt-br/deities/?name=Selune'), (200, 'Divindades'))
        request = open_url.call_args.args[0]
        self.assertEqual(request.full_url, 'https://dndtools.quest/pt-br/deities/?name=Selune')
        self.assertEqual(request.get_method(), 'GET')
        self.assertEqual(open_url.call_args.kwargs['timeout'], 30)

    @patch('check_public_pages.urlopen')
    def test_rejects_external_and_non_relative_urls_before_network(self, open_url):
        for path in ('https://elsewhere.invalid/', '//elsewhere.invalid/', 'pt-br/'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                check_page(path)
        open_url.assert_not_called()

    @patch('check_public_pages.urlopen', side_effect=TimeoutError('Timed out'))
    def test_network_failures_are_not_reported_as_success(self, open_url):
        with self.assertRaises(TimeoutError):
            check_page('/pt-br/')


if __name__ == '__main__':
    unittest.main()
