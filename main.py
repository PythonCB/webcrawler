import sys
import asyncio
from crawl import crawl_site_async
from json_report import write_json_report

def get_html(url):
    response = requests.get(url, headers={"User-Agent": "BootCrawler/1.0"})
    if response.status_code >= 400:
        raise Exception(f"HTTP error {response.status_code}")
    content_type = response.headers.get('content-type', '')
    if 'text/html' not in content_type:
        raise Exception("content type header is not text/html")
    return response.text

def crawl_page(base_url, current_url=None, page_data=None):
    """
    base_url: is the root URL of the website we're crawling
    current_url: is the current URL we're crawling
    page_data: dictionary stores all the rich data we've extracted from each page, keyed by normalized URL
    """

    if current_url is None:
        current_url = base_url
    if page_data is None:
        page_data = {}
    
    # Make sure the current_url is on the same domain as the base_url. If it's not, just return.
    parsed_base = parse.urlparse(base_url)
    parsed_current = parse.urlparse(current_url)
    if parsed_base.netloc != parsed_current.netloc:
        # print("base and current do not have same domain")
        return page_data

    # Get a normalized version of the current_url
    current_url_norm = normalize_url(current_url)

    # Check if we've already crawled this page by checking if the normalized URL is already a key in the page_data
    if current_url_norm in page_data:
        # print("already visited", current_url_norm)
        return page_data

    # Get the HTML from the current URL, and add a print statement so you can watch your crawler in real-time.
    try:
        html = get_html(current_url)
    except Exception as e:
        return page_data

    print("crawling:", current_url)
    
    # extract page_data and add to dictionary
    curr_page_data = extract_page_data(html, current_url)
    page_data[current_url_norm] = curr_page_data 
    
    # Get all the URLs from the response body HTML
    urls = curr_page_data['outgoing_links']

    # loop thru urls and recursively crawl
    for url in urls:
        page_data = crawl_page(base_url, url, page_data)
    
    return page_data
    


async def main():
    args = sys.argv
    if len(args) < 4:
        print("usage python main.py <base_url> <max_concurrency> <max_pages>")
        sys.exit(1)
    if len(args) > 4:
        print("too many arguments provided")
        sys.exit(1)

    base_url = args[1]

    if not args[2].isdigit():
        print("max_concurrency must be an integer")
        sys.exit(1)
    if not args[3].isdigit():
        print("max_pages must be an integer")
        sys.exit(1)

    max_concurrency = int(args[2])
    max_pages = int(args[3])

    print(f"Starting async crawl of: {base_url}")

    page_data = await crawl_site_async(base_url, max_concurrency, max_pages)

    write_json_report(page_data)

    sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
