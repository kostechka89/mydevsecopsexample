import ssl
import unittest
from unittest.mock import MagicMock, patch

import app


class HttpsImportTests(unittest.TestCase):
    def test_certificate_and_hostname_are_verified(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'example data'
        with patch('app.urlopen', return_value=response) as request:
            self.assertEqual(app.download_source('https://example.org/data'), b'example data')
        context = request.call_args.kwargs['context']
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        self.assertEqual(request.call_args.kwargs['timeout'], 10)

    def test_http_source_is_rejected(self):
        with patch('app.urlopen') as request:
            with self.assertRaises(ValueError):
                app.download_source('http://example.org/data')
            request.assert_not_called()

    def test_invalid_certificate_is_not_ignored(self):
        with patch('app.urlopen', side_effect=ssl.SSLCertVerificationError('untrusted certificate')):
            with self.assertRaises(ssl.SSLCertVerificationError):
                app.download_source('https://example.org/data')
