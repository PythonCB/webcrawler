import unittest
from crawl import normalize_url, get_heading_from_html, get_first_paragraph_from_html, get_urls_from_html, get_images_from_html, extract_page_data


class TestCrawl(unittest.TestCase):
    def test_normalize_url(self):
        input_url = "https://www.boot.dev/blog/path"
        actual = normalize_url(input_url)
        expected = "www.boot.dev/blog/path"
        self.assertEqual(actual, expected)

    def test_normalize_url2(self):
        input_url = "https://www.boot.dev/blog/path/"
        actual = normalize_url(input_url)
        expected = "www.boot.dev/blog/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_w_query(self):
        input_url = "https://www.boot.dev/blog/path?user=yomamma&sofat=true"
        actual = normalize_url(input_url)
        expected = "www.boot.dev/blog/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_w_section(self):
        input_url = "https://www.boot.dev/blog/path?user=yomamma&sofat=true#section1"
        actual = normalize_url(input_url)
        expected = "www.boot.dev/blog/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_w_port(self):
        input_url = "https://www.boot.dev:1492/blog/path?user=yomamma&sofat=true#section1"
        actual = normalize_url(input_url)
        expected = "www.boot.dev:1492/blog/path"
        self.assertEqual(actual, expected)

    def test_get_heading_from_html_basic(self):
        input_body = '<html><body><h1>Test Title</h1></body></html>'
        actual = get_heading_from_html(input_body)
        expected = "Test Title"
        self.assertEqual(actual, expected)

    def test_get_first_paragraph_from_html_main_priority(self):
        input_body = '''<html><body>
            <p>Outside paragraph.</p>
            <main>
                <p>Main paragraph.</p>
            </main>
        </body></html>'''
        actual = get_first_paragraph_from_html(input_body)
        expected = "Main paragraph."
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_absolute(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a href="https://crawler-test.com"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_relative(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a href="/about"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/about"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_page(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a href="hello.html"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/hello.html"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_parent_directory(self):
        input_url = "https://crawler-test.com/blog/post"
        input_body = '<html><body><a href="../about">About</a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/about"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_fragment_only(self):
        input_url = "https://crawler-test.com/page"
        input_body = '<html><body><a href="#section1">Section</a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/page#section1"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_query_only(self):
        input_url = "https://crawler-test.com/articles"
        input_body = '<html><body><a href="?page=2">Next</a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/articles?page=2"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_multiple_links(self):
        input_url = "https://crawler-test.com"
        input_body = '''
            <html>
                <body>
                    <a href="/about">About</a>
                    <a href="contact.html">Contact</a>
                </body>
            </html>
        '''
        actual = get_urls_from_html(input_body, input_url)
        expected = [
            "https://crawler-test.com/about",
            "https://crawler-test.com/contact.html"
        ]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_missing_href(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a>Broken Link</a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = []
        self.assertEqual(actual, expected)

    def test_get_images_from_html_relative(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img src="/logo.png" alt="Logo"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/logo.png"]
        self.assertEqual(actual, expected)

    def test_get_images_from_html_absolute(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img src="https://cdn.com/logo.png"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://cdn.com/logo.png"]
        self.assertEqual(actual, expected)

    def test_get_images_from_html_same_directory(self):
        input_url = "https://crawler-test.com/blog/"
        input_body = '<html><body><img src="image.png"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/blog/image.png"]
        self.assertEqual(actual, expected)

    def test_get_images_from_html_parent_directory(self):
        input_url = "https://crawler-test.com/blog/post/"
        input_body = '<html><body><img src="../logo.png"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/blog/logo.png"]
        self.assertEqual(actual, expected)

    def test_get_images_from_html_multiple(self):
        input_url = "https://crawler-test.com"
        input_body = '''
            <html><body>
                <img src="/logo.png">
                <img src="banner.jpg">
            </body></html>
        '''
        actual = get_images_from_html(input_body, input_url)
        expected = [
            "https://crawler-test.com/logo.png",
            "https://crawler-test.com/banner.jpg"
        ]
        self.assertEqual(actual, expected)

    def test_get_images_from_html_missing_src(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img alt="Logo"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = []
        self.assertEqual(actual, expected)

    def test_get_images_from_html_protocol_relative(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img src="//cdn.com/logo.png"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        expected = ["https://cdn.com/logo.png"]
        self.assertEqual(actual, expected)

    def test_extract_page_data_basic(self):
        input_url = "https://crawler-test.com"
        input_body = '''<html><body>
            <h1>Test Title</h1>
            <p>This is the first paragraph.</p>
            <a href="/link1">Link 1</a>
            <img src="/image1.jpg" alt="Image 1">
        </body></html>'''
        actual = extract_page_data(input_body, input_url)
        expected = {
            "url": "https://crawler-test.com",
            "heading": "Test Title",
            "first_paragraph": "This is the first paragraph.",
            "outgoing_links": ["https://crawler-test.com/link1"],
            "image_urls": ["https://crawler-test.com/image1.jpg"]
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data(self):
        input_url = "https://crawler-test.com"
        input_body = """
            <html>
                <body>
                    <h1>Welcome</h1>
                    <p>This is the first paragraph.</p>
                    <a href="/about">About</a>
                    <img src="/logo.png">
                </body>
            </html>
        """

        result = extract_page_data(input_body, input_url)

        expected = {
            "url": "https://crawler-test.com",
            "heading": "Welcome",
            "first_paragraph": "This is the first paragraph.",
            "outgoing_links": ["https://crawler-test.com/about"],
            "image_urls": ["https://crawler-test.com/logo.png"],
        }

        self.assertEqual(result, expected)

if __name__ == "__main__":
    unittest.main()
