from urllib import parse
from bs4 import BeautifulSoup
import asyncio
import aiohttp 

def normalize_url(url):
    """
    Normalize a URL by removing fragments and query parameters.
    """

    parsed_url = parse.urlparse(url)
    path = parsed_url.path.rstrip('/')
    normalized_url = f"{parsed_url.netloc}{path}"
    return normalized_url

def get_heading_from_html(html):
    """Return the first `<h1>` text found in the provided HTML.

    If no `<h1>` exists, an empty string is returned. We use
    BeautifulSoup to parse the markup so callers can safely
    pass in a full document or a fragment.
    """

    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    return h1.get_text(strip=True) if h1 else ""


def get_first_paragraph_from_html(html):
    """Extract the first paragraph text, preferring `<main>` content.

    If there is a `<main>` element with at least one `<p>`, the first
    paragraph inside `<main>` is returned. Otherwise we fall back to the
    first `<p>` in the entire document. If no paragraphs are found we
    return an empty string.
    """

    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    if main:
        p = main.find("p")
        if p:
            return p.get_text(strip=True)
    # fallback to the first paragraph anywhere
    p = soup.find("p")
    return p.get_text(strip=True) if p else ""


def get_urls_from_html(html, current_page_url):
    soup = BeautifulSoup(html, "html.parser")
    anchors = soup.find_all("a")
    result = []

    for a in anchors:
        href = a.get("href")
        if not href:
            continue

        absolute_url = parse.urljoin(current_page_url, href)
        parsed = parse.urlparse(absolute_url)

        # Only keep http/https links
        if parsed.scheme in ("http", "https"):
            result.append(absolute_url)

    return result


def get_images_from_html(html, current_page_url):
    """
    html: an HTML string
    current_page_url: the URL of the page that produced the HTML. We use it with
    :func:`urllib.parse.urljoin` to resolve any relative image paths to absolute
    URLs.

    Returns a list of absolute image URLs found in the markup. The list is
    *not* normalized and only contains HTTP/HTTPS schemes. Anchors without a
    ``src`` attribute are ignored.
    """
    soup = BeautifulSoup(html, "html.parser")
    images = soup.find_all("img")
    result = []

    for img in images:
        src = img.get("src")
        if not src:
            continue

        absolute_url = parse.urljoin(current_page_url, src)
        parsed = parse.urlparse(absolute_url)

        # Only keep http/https links
        if parsed.scheme in ("http", "https"):
            result.append(absolute_url)

    return result

    
def extract_page_data(html, page_url):
    """
    html: is an HTML string
    page_url: is the absolute URL of the page (used for converting relative URLs)
    returns: a dictionary with keys: url, heading, first_paragraph, outgoing_links, image_urls
    """
    heading = get_heading_from_html(html)
    first_paragraph = get_first_paragraph_from_html(html)
    outgoing_links = get_urls_from_html(html, page_url)
    image_urls = get_images_from_html(html, page_url)

    return {
        "url": page_url,
        "heading": heading,
        "first_paragraph": first_paragraph,
        "outgoing_links": outgoing_links,
        "image_urls": image_urls,
    }

class AsyncCrawler:
    """
    class to manage shared state for your crawler.
    """

    def __init__(self, base_url, max_concurrency, max_pages):
        self.base_url = base_url
        self.base_domain = parse.urlparse(base_url).netloc
        self.page_data = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.max_pages = max_pages
        self.should_stop = False 
        self.all_tasks = set()

    async def __aenter__(self):
	    self.session = aiohttp.ClientSession()
	    return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
	    await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.page_data:
                return False
            if len(self.page_data) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl")
                for task in self.all_tasks:
                    if not task.done():
                        task.cancel()
                return False
            return True


    async def get_html(self, url):
        try:
            async with self.session.get(url) as response:
                if response.status > 399:
                    print(f"Error: HTTP {response.status} for {url}")
                    return None

                content_type = response.headers.get("content-type", "")
                if "text/html" not in content_type:
                    print(f"Error: Non-HTML content {content_type} for {url}")
                    return None

                return await response.text()
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
 

    async def crawl_page(self, current_url):
        if self.should_stop:
            return 

        current_url_obj = parse.urlparse(current_url)
        if current_url_obj.netloc != self.base_domain:
            return

        normalized_url = normalize_url(current_url)

        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return

        async with self.semaphore:
            print(
                f"Crawling {current_url} (Active: {self.max_concurrency - self.semaphore._value})"
            )
            html = await self.get_html(current_url)
            if html is None:
                return

            page_info = extract_page_data(html, current_url)
            async with self.lock:
                self.page_data[normalized_url] = page_info

            next_urls = get_urls_from_html(html, self.base_url)

        if self.should_stop:
            return 

        tasks = []
        for next_url in next_urls:
            task = asyncio.create_task(self.crawl_page(next_url))
            tasks.append(task)
            self.all_tasks.add(task)

        if tasks:
            try:
                await asyncio.gather(*tasks, return_exceptions=True)
            finally:
                for task in tasks:
                    self.all_tasks.discard(task)

    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()

          