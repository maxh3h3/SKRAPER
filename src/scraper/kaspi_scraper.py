"""
Kaspi.kz Marketplace Scraper

This module handles web scraping of product data from Kaspi.kz marketplace.
It extracts product information including names, prices, and categories.
"""

import requests
from bs4 import BeautifulSoup
import time
import json
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
import re

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class KaspiScraper:
    """
    A web scraper for Kaspi.kz marketplace that extracts product information.
    """
    
    def __init__(self, delay: float = 1.0):
        """
        Initialize the scraper with configurable delay between requests.
        
        Args:
            delay: Delay in seconds between requests to be respectful to the server
        """
        self.delay = delay
        self.session = requests.Session()
        
        # Rotate user agents to avoid detection
        self.user_agents = [
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.1 Safari/605.1.15',
        ]
        
        # Set up session with better headers
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8,kk;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
            'DNT': '1',
            'Sec-GPC': '1',
        })
        
        # Initialize session by visiting main page first
        self._initialize_session()
    
    def _initialize_session(self):
        """Initialize session by visiting the main page to get cookies"""
        try:
            import random
            user_agent = random.choice(self.user_agents)
            self.session.headers.update({'User-Agent': user_agent})
            
            logger.info("Initializing session with kaspi.kz...")
            response = self.session.get('https://kaspi.kz/', timeout=10)
            if response.status_code == 200:
                logger.info("Session initialized successfully")
                time.sleep(2)  # Wait a bit before first real request
            else:
                logger.warning(f"Session initialization returned status {response.status_code}")
        except Exception as e:
            logger.warning(f"Failed to initialize session: {e}")
        
    def get_page(self, url: str, retry_count: int = 0) -> Optional[BeautifulSoup]:
        """
        Fetch and parse a web page with retry logic and user agent rotation.
        
        Args:
            url: URL to fetch
            retry_count: Current retry attempt (for recursion)
            
        Returns:
            BeautifulSoup object or None if request fails
        """
        max_retries = 3
        
        try:
            # Rotate user agent for each request
            import random
            user_agent = random.choice(self.user_agents)
            self.session.headers.update({'User-Agent': user_agent})
            
            logger.info(f"Fetching: {url} (attempt {retry_count + 1})")
            
            # Add random delay variation to appear more human-like
            delay_variation = random.uniform(0.5, 1.5)
            actual_delay = self.delay + delay_variation
            
            response = self.session.get(url, timeout=15)  # Increased timeout
            response.raise_for_status()
            
            # Check if we got a valid response (not a blocking page)
            # Only flag as blocked if we have clear blocking indicators AND missing product data
            has_blocking_indicators = (
                'access denied' in response.text.lower() or
                'you have been blocked' in response.text.lower() or
                len(response.text) < 1000
            )
            
            has_product_data = (
                'BACKEND.components.catalog' in response.text or
                'unitPrice' in response.text or
                'shopLink' in response.text
            )
            
            if has_blocking_indicators or not has_product_data:
                logger.warning(f"Possible bot detection or blocking detected for {url} (response size: {len(response.text)})")
                if retry_count < max_retries:
                    wait_time = (retry_count + 1) * 5  # Much longer wait
                    logger.info(f"Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                    return self.get_page(url, retry_count + 1)
                else:
                    logger.error(f"Max retries reached for {url}")
                    return None
            
            # Add delay to be respectful
            time.sleep(actual_delay)
            
            return BeautifulSoup(response.content, 'html.parser')
            
        except requests.RequestException as e:
            logger.warning(f"Request error for {url}: {e}")
            if retry_count < max_retries:
                wait_time = (retry_count + 1) * 2  # Exponential backoff
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                return self.get_page(url, retry_count + 1)
            else:
                logger.error(f"Max retries reached for {url}")
                return None
        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}")
            return None
    
    def extract_product_data(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Extract product data from a category page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            List of dictionaries containing product information
        """
        products = []
        
        # First, try to extract data from JavaScript variables
        js_products = self._extract_from_javascript(soup)
        if js_products:
            logger.info(f"Extracted {len(js_products)} products from JavaScript data")
            return js_products  # Return all products from this page
        
        # Fallback to HTML parsing if JavaScript extraction fails
        logger.info("JavaScript extraction failed, trying HTML parsing...")
        
        # Common selectors for product information on e-commerce sites
        product_selectors = [
            '.item-card',  # Common class for product cards
            '.product-item',
            '.item',
            '[data-testid*="product"]',
            '.catalog-item'
        ]
        
        product_elements = []
        for selector in product_selectors:
            product_elements = soup.select(selector)
            if product_elements:
                logger.info(f"Found {len(product_elements)} products using selector: {selector}")
                break
        
        if not product_elements:
            logger.warning("No product elements found with common selectors")
            # Let's try to find any elements that might contain product info
            product_elements = soup.find_all(['div', 'article'], class_=re.compile(r'(item|product|card)', re.I))
            logger.info(f"Found {len(product_elements)} potential product elements")
        
        for element in product_elements:  # Get all products from this page
            product_data = self._extract_single_product(element)
            if product_data:
                products.append(product_data)
        
        return products
    
    def _extract_from_javascript(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Extract product data from JavaScript variables in the page.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            List of product dictionaries
        """
        products = []
        
        try:
            # Find script tags containing product data
            script_tags = soup.find_all('script')
            
            for script in script_tags:
                if script.string and ('BACKEND.components.catalog' in script.string or 
                                    'products' in script.string.lower()):
                    script_content = script.string
                    
                    # Try multiple extraction patterns for better reliability
                    patterns_tried = []
                    
                    # Pattern 1: Original working pattern
                    pattern1 = r'"title":"([^"]*)","brand":"([^"]*)",[^}]*"unitPrice":(\d+),"unitSalePrice":(\d+)'
                    matches1 = re.findall(pattern1, script_content)
                    patterns_tried.append(f"Pattern1: {len(matches1)} matches")
                    
                    # Pattern 2: Alternative price structure
                    pattern2 = r'"title":"([^"]*)","brand":"([^"]*)",[^}]*"price":(\d+)'
                    matches2 = re.findall(pattern2, script_content)
                    patterns_tried.append(f"Pattern2: {len(matches2)} matches")
                    
                    # Pattern 3: More flexible pattern
                    pattern3 = r'"title":"([^"]*)"[^}]*"unitPrice":(\d+)[^}]*"unitSalePrice":(\d+)'
                    matches3 = re.findall(pattern3, script_content)
                    patterns_tried.append(f"Pattern3: {len(matches3)} matches")
                    
                    logger.info(f"JavaScript extraction patterns: {patterns_tried}")
                    
                    # Choose the pattern that found the MOST products (not just the first one that worked)
                    pattern_results = [
                        (len(matches1), matches1, 'pattern1'),
                        (len(matches2), matches2, 'pattern2'), 
                        (len(matches3), matches3, 'pattern3')
                    ]
                    
                    # Sort by number of matches (descending) and pick the best
                    pattern_results.sort(key=lambda x: x[0], reverse=True)
                    best_count, best_raw_matches, best_pattern = pattern_results[0]
                    
                    logger.info(f"Using {best_pattern} with {best_count} matches")
                    
                    # Convert matches based on the pattern used
                    best_matches = []
                    if best_pattern == 'pattern1' and best_raw_matches:
                        best_matches = [(m[0], m[1], float(m[3]) if m[3] else float(m[2])) for m in best_raw_matches]
                    elif best_pattern == 'pattern2' and best_raw_matches:
                        best_matches = [(m[0], m[1], float(m[2])) for m in best_raw_matches]  
                    elif best_pattern == 'pattern3' and best_raw_matches:
                        best_matches = [(m[0], '', float(m[2]) if m[2] else float(m[1])) for m in best_raw_matches]
                    
                    # Create product objects
                    for title, brand, price in best_matches:
                        product = {
                            'name': title,
                            'brand': brand,
                            'price': price,
                            'rating': None,
                            'reviews_count': 0,
                            'url': None
                        }
                        products.append(product)
                    
                    if products:
                        # Extract additional data (URLs, ratings)
                        link_pattern = r'"shopLink":"([^"]*)"'
                        links = re.findall(link_pattern, script_content)
                        
                        rating_pattern = r'"rating":([^,]*),"[^"]*reviewsQuantity":(\d+)'
                        ratings = re.findall(rating_pattern, script_content)
                        
                        # Match URLs and ratings to products
                        for i, product in enumerate(products):
                            if i < len(links):
                                product['url'] = f'https://kaspi.kz/shop{links[i]}'
                            if i < len(ratings):
                                try:
                                    product['rating'] = float(ratings[i][0]) if ratings[i][0] and ratings[i][0] != 'null' else None
                                    product['reviews_count'] = int(ratings[i][1]) if ratings[i][1] else 0
                                except (ValueError, IndexError):
                                    pass
                        
                        logger.info(f"Extracted {len(products)} products from JavaScript data")
                        break  # Found products, no need to continue
                    else:
                        # Check if productListData is undefined (common on page 3+)
                        if 'productListData: undefined' in script_content:
                            logger.warning("Found productListData: undefined - this page may require JavaScript rendering")
                            # This is the issue we identified - page loads but data is undefined
                        else:
                            logger.info("No products found in catalog script, trying next script...")
                        continue
                    
        except Exception as e:
            logger.error(f"Error extracting from JavaScript: {e}")
        
        return products
    
    def _parse_js_product(self, item: Dict) -> Optional[Dict]:
        """
        Parse a product item from JavaScript data.
        
        Args:
            item: Dictionary containing product data from JavaScript
            
        Returns:
            Product dictionary or None if parsing fails
        """
        try:
            product = {}
            
            # Extract name
            if 'name' in item:
                product['name'] = item['name']
            elif 'title' in item:
                product['name'] = item['title']
            
            # Extract price
            if 'unitPrice' in item:
                product['price'] = float(item['unitPrice'])
            elif 'price' in item:
                product['price'] = float(item['price'])
            elif 'unitSalePrice' in item:
                product['price'] = float(item['unitSalePrice'])
            
            # Extract URL
            if 'shopLink' in item:
                product['url'] = 'https://kaspi.kz/shop' + item['shopLink']
            elif 'link' in item:
                product['url'] = 'https://kaspi.kz/shop' + item['link']
            
            # Extract additional info
            if 'rating' in item:
                product['rating'] = item['rating']
            if 'reviewsQuantity' in item:
                product['reviews_count'] = item['reviewsQuantity']
            if 'manufacturerName' in item:
                product['brand'] = item['manufacturerName']
            
            # Only return if we have at least name and price
            if 'name' in product and 'price' in product:
                return product
                
        except Exception as e:
            logger.error(f"Error parsing product from JavaScript: {e}")
        
        return None
    
    def _extract_single_product(self, element) -> Optional[Dict]:
        """
        Extract data from a single product element.
        
        Args:
            element: BeautifulSoup element containing product information
            
        Returns:
            Dictionary with product data or None if extraction fails
        """
        try:
            product = {}
            
            # Try to extract product name
            name_selectors = [
                '.item-card__name',
                '.product-name',
                '.item-title',
                'h3', 'h4', 'h5',
                '[data-testid*="name"]',
                '.title'
            ]
            
            for selector in name_selectors:
                name_elem = element.select_one(selector)
                if name_elem:
                    product['name'] = name_elem.get_text(strip=True)
                    break
            
            # Try to extract price
            price_selectors = [
                '.item-card__prices-price',
                '.price',
                '.product-price',
                '[data-testid*="price"]',
                '.cost'
            ]
            
            for selector in price_selectors:
                price_elem = element.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    # Extract numeric price
                    price_match = re.search(r'[\d\s,]+', price_text.replace('₸', '').replace(' ', ''))
                    if price_match:
                        try:
                            product['price'] = float(price_match.group().replace(',', '').replace(' ', ''))
                            break
                        except ValueError:
                            continue
            
            # Try to extract product URL
            link_elem = element.find('a', href=True)
            if link_elem:
                product['url'] = urljoin('https://kaspi.kz', link_elem['href'])
            
            # Only return if we have at least name and price
            if 'name' in product and 'price' in product:
                return product
                
        except Exception as e:
            logger.error(f"Error extracting product data: {e}")
        
        return None
    
    def scrape_category(self, category_url: str, max_products: int = 24, max_pages: int = 2) -> List[Dict]:
        """
        Scrape products from a category page with standardized pagination.
        
        Note: Fixed to 2 pages (24 products) due to Kaspi.kz's pagination limitations.
        Page 3+ typically have undefined productListData requiring JavaScript rendering.
        
        Args:
            category_url: URL of the category page
            max_products: Maximum number of products to scrape (fixed at 24)
            max_pages: Maximum number of pages to scrape (fixed at 2)
            
        Returns:
            List of product dictionaries (up to 24 products)
        """
        # Override parameters to ensure consistency across all scraping
        max_products = 24
        max_pages = 2
        
        logger.info(f"Scraping category with standardized limits: {max_products} products, {max_pages} pages")
        all_products = []
        
        for page_num in range(1, max_pages + 1):
            # Construct the page URL
            if page_num == 1:
                page_url = category_url
            else:
                # Add page parameter
                separator = '&' if '?' in category_url else '?'
                page_url = f"{category_url}{separator}page={page_num}"
            
            logger.info(f"Scraping page {page_num}: {page_url}")
            
            # Get the page
            soup = self.get_page(page_url)
            if not soup:
                logger.warning(f"Failed to fetch page {page_num}, skipping...")
                continue
            
            # Extract products from this page
            page_products = self.extract_product_data(soup)
            
            if not page_products:
                logger.warning(f"No products found on page {page_num}")
                # If we get no products, we might have reached the end
                if page_num > 1:
                    logger.info("✅ Natural end of pagination - category has no more products")
                    break
                else:
                    logger.warning("❌ No products found on first page - possible blocking or empty category")
                continue
            
            logger.info(f"Extracted {len(page_products)} products from page {page_num}")
            all_products.extend(page_products)
            
            # Check if we've reached our target
            if len(all_products) >= max_products:
                logger.info(f"Reached target of {max_products} products, stopping")
                break
        
        # Limit to max_products and remove duplicates (in case of overlap)
        unique_products = []
        seen_names = set()
        
        for product in all_products:
            # Use name + price as unique identifier
            identifier = f"{product.get('name', '')}-{product.get('price', 0)}"
            if identifier not in seen_names:
                seen_names.add(identifier)
                unique_products.append(product)
            
            if len(unique_products) >= max_products:
                break
        
        logger.info(f"Final result: {len(unique_products)} unique products from {len(all_products)} total scraped")
        return unique_products
    
    def save_data(self, data: List[Dict], filename: str):
        """
        Save scraped data to JSON file.
        
        Args:
            data: List of product dictionaries
            filename: Output filename
        """
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Data saved to {filename}")


def main():
    """
    Main function to test the scraper with portable speakers category.
    """
    scraper = KaspiScraper(delay=2.0)  # 2 second delay to be respectful
    
    # Test with portable speakers category
    category_url = "https://kaspi.kz/shop/c/portable%20speakers/"
    
    logger.info("Starting Kaspi.kz scraper test...")
    products = scraper.scrape_category(category_url)
    
    if products:
        logger.info(f"Successfully scraped {len(products)} products")
        
        # Save to file
        output_file = "/tmp/portable_speakers.json"
        scraper.save_data(products, output_file)
        
        # Print sample data
        print("\nSample scraped data:")
        for i, product in enumerate(products[:3]):
            print(f"{i+1}. {product}")
    else:
        logger.warning("No products were scraped. The website structure might have changed.")


if __name__ == "__main__":
    main()
