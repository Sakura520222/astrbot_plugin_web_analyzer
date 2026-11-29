"""Test text recognition, full URL parsing and destination rules separately."""

import unittest

from test_support import check_url, extract_urls, parse_url


class ExtractUrlsTests(unittest.TestCase):
    def test_case_insensitive_schemes_and_cjk_punctuation(self):
        self.assertEqual(
            extract_urls("看HTTPS://example.com/a?b=1，然后「http://foo.cn/bar」。"),
            ["HTTPS://example.com/a?b=1", "http://foo.cn/bar"],
        )

    def test_strips_unmatched_closing_parentheses_from_protocol_urls(self):
        url = "https://x.com/someone/status/123"
        for text in (f"{url})", f"[source]({url})", f"({url}))。"):
            with self.subTest(text=text):
                self.assertEqual(extract_urls(text), [url])

    def test_preserves_parentheses_that_are_part_of_the_url(self):
        cases = (
            "https://example.com/wiki/Foo_(bar)",
            "https://example.com/a)/Foo_(bar)",
            "https://example.com/wiki/Foo_%28bar%29",
            "https://example.com/a/nested_(foo_(bar))",
        )
        for url in cases:
            with self.subTest(url=url):
                self.assertEqual(extract_urls(f"[source]({url})"), [url])

    def test_preserves_paired_delimiters_in_bare_urls(self):
        self.assertEqual(
            extract_urls("(www.example.com/wiki/Foo_(bar)?q[]=a)", True),
            ["https://www.example.com/wiki/Foo_(bar)?q[]=a"],
        )
        self.assertEqual(
            extract_urls("[www.example.com/?q=[abc]]", True),
            ["https://www.example.com/?q=[abc]"],
        )

    def test_quoting_and_markdown_destinations(self):
        self.assertEqual(
            extract_urls(
                "<https://example.com/a)> **https://example.org/path** "
                "[https://example.net/path](https://example.com/final) "
                "`https://example.org/t?q=1`",
                True,
            ),
            [
                "https://example.com/a)",
                "https://example.org/path",
                "https://example.com/final",
                "https://example.org/t?q=1",
            ],
        )

    def test_no_protocol_is_opt_in_and_uses_configured_scheme(self):
        text = "x.com:8080?a=1#view https://example.org/ //example.net/#note"
        self.assertEqual(extract_urls(text), ["https://example.org/"])
        self.assertEqual(
            extract_urls(text, True, "http"),
            [
                "http://x.com:8080?a=1#view",
                "https://example.org/",
                "http://example.net/#note",
            ],
        )
        self.assertEqual(extract_urls("x.com#foo 123.example.com/new"), [])
        self.assertEqual(
            extract_urls("x.com#foo 123.example.com/new", True),
            ["https://x.com#foo", "https://123.example.com/new"],
        )

    def test_recognizes_unicode_hosts_paths_and_modern_tlds(self):
        self.assertEqual(
            extract_urls(
                "例子.中国/路径，https://example.com/路径?q=中文。 a.dev/a b.museum",
                True,
            ),
            [
                "https://例子.中国/路径",
                "https://example.com/路径?q=中文",
                "https://a.dev/a",
                "https://b.museum",
            ],
        )

    def test_recognizes_standard_ip_literals_and_localhost_as_candidates(self):
        self.assertEqual(
            extract_urls("localhost:6185/ [::1]:6185 8.8.8.8 HTTPS://[::1]/", True),
            [
                "https://localhost:6185/",
                "https://[::1]:6185",
                "https://8.8.8.8",
                "HTTPS://[::1]/",
            ],
        )

    def test_non_link_tokens_do_not_become_bare_links(self):
        for text in (
            "3522.727273",
            "v2026.11.29",
            "v1.2.3.4",
            "app.example.1",
            "person@example.com",
            "mailto:first.last@example.com",
            "ftp://example.com/path",
            "custom://example.com",
            "badhttps://example.com",
            "relative/example.com",
            r"C:\tmp\example.com",
            "C:/tmp/example.com",
            "backup.tar.gz",
            "file.txt",
            "example.unknown",
            "bad..example.com",
            "example.com:bad",
            "example.com:99999",
        ):
            with self.subTest(text=text):
                self.assertEqual(extract_urls(text, True), [])

    def test_explicit_scheme_does_not_require_public_root_tld(self):
        self.assertEqual(
            extract_urls("https://test.internal:8000/x app.internal", True),
            ["https://test.internal:8000/x"],
        )


class ParseUrlTests(unittest.TestCase):
    def test_normalizes_only_scheme_and_authority(self):
        for tail in (
            "",
            "/",
            "/Path/",
            "/Path//",
            "/Path%2f?",
            "/Path?q=a,b)&q=2#",
            "?q=1#x",
            "#view",
        ):
            with self.subTest(tail=tail):
                self.assertEqual(
                    parse_url(f"HTTPS://Example.COM.:08443{tail}").url,
                    f"https://example.com.:8443{tail}",
                )
        self.assertEqual(parse_url("https://EXAMPLE.COM").port, 443)
        self.assertEqual(
            parse_url("http://[2001:0DB8::0001]:8000/").authority, "[2001:db8::1]:8000"
        )
        self.assertEqual(
            parse_url("https://例子.中国/路径").url,
            "https://xn--fsqu00a.xn--fiqs8s/路径",
        )

    def test_rejects_malformed_or_unsupported_inputs(self):
        for url in (
            "ftp://example.com",
            "file:///tmp/example",
            "javascript:alert(1)",
            "example.com",
            "https://",
            "https:///example.com",
            "https://a..com",
            "https://_bad.example.com",
            "https://-bad.example.com",
            "https://x.com:bad",
            "https://x.com:",
            "https://x.com:0",
            "https://x.com:65536",
            "https://x.com/%20 x",
            "https://example.com/a\tb",
            "https://example.com/a\x00",
            "https://[::1]suffix",
            "https://[::1",
            "https://[fe80::1%25lo]",
            "https://3522.727273/",
            "https://app.example.1/",
            "https://0x1/",
            "https://0177.0.0.1/",
            "https://127.1/",
            "https://user:password@example.com/",
            "https://exam%70le.com/",
            r"https://example.com\page",
            "https://example.com：443",
        ):
            with self.subTest(url=url):
                self.assertIsNone(parse_url(url))
                self.assertIsNone(check_url(url, allow_local=True))


class DestinationRuleTests(unittest.TestCase):
    def test_default_rejects_local_literals_and_localhost_names(self):
        for url in (
            "http://127.0.0.1:6185/",
            "http://10.0.0.1/",
            "http://192.168.1.1/",
            "http://169.254.1.1/",
            "http://[::1]/",
            "http://[::ffff:127.0.0.1]/",
            "http://localhost:6185/",
            "http://APP.LOCALHOST./",
            "http://100.64.0.1/",
            "http://224.0.0.1/",
            "http://0.0.0.0/",
        ):
            with self.subTest(url=url):
                self.assertIsNone(check_url(url))
                self.assertIsNotNone(check_url(url, allow_local=True))

    def test_accepts_public_urls(self):
        for url in (
            "https://example.com/x",
            "http://8.8.8.8/",
            "http://[2606:4700::1111]/",
        ):
            with self.subTest(url=url):
                self.assertIsNotNone(check_url(url))

    def test_host_rules_ignore_ports_unless_a_rule_specifies_one(self):
        self.assertIsNone(
            check_url(
                "https://ads.example.com.:8443/", blocked_domains=["EXAMPLE.COM."]
            )
        )
        self.assertIsNone(
            check_url("https://example.com/", blocked_domains=["example.com:443"])
        )
        self.assertIsNotNone(
            check_url("https://example.com:8443/", blocked_domains=["example.com:443"])
        )
        self.assertIsNone(
            check_url("https://[::1]:8123/", True, blocked_domains=["[::1]:8123"])
        )
        self.assertIsNone(check_url("https://[::1]/", True, blocked_domains=["::1"]))

    def test_ip_rules_match_ipv4_and_mapped_ipv6_equally(self):
        cases = (
            ("192.0.2.1", "[::ffff:c000:201]", "192.0.2.1:"),
            ("[::ffff:192.0.2.1]", "192.0.2.1", "[::ffff:"),
            ("[::ffff:c000:201]", "192.0.2.1", "[::ffff:"),
        )
        for host, rule, authority_prefix in cases:
            url = f"https://{host}:8443/demo/"
            with self.subTest(host=host, rule=rule):
                self.assertIsNone(check_url(url, True, blocked_domains=[rule]))
                self.assertIsNone(
                    check_url(url, True, blocked_domains=[f"{rule}:8443"])
                )
                allowed = check_url(url, True, allowed_domains=[f"{rule}:8443"])
                self.assertTrue(allowed.url.startswith(f"https://{authority_prefix}"))
                self.assertTrue(allowed.url.endswith(":8443/demo/"))
                self.assertIsNone(check_url(url, True, allowed_domains=[f"{rule}:443"]))

    def test_domain_rules_use_idna_and_label_boundaries(self):
        self.assertIsNone(
            check_url("https://xn--bcher-kva.de/", blocked_domains=["BÜCHER.DE"])
        )
        self.assertIsNotNone(
            check_url("https://shop.bücher.de/", allowed_domains=["xn--bcher-kva.de"])
        )
        self.assertIsNone(
            check_url("https://notexample.com/", allowed_domains=["example.com"])
        )
        self.assertIsNotNone(
            check_url("https://notexample.com/", blocked_domains=["example.com"])
        )

    def test_blocklist_precedes_allowlist(self):
        self.assertIsNone(
            check_url(
                "https://x.example.com/",
                allowed_domains=["example.com"],
                blocked_domains=["x.example.com"],
            )
        )
        self.assertIsNone(
            check_url("https://other.com/", allowed_domains=["example.com"])
        )


if __name__ == "__main__":
    unittest.main()
