"""
Kaspi.kz Categories Scraper

This module scrapes available categories from Kaspi.kz for the dashboard UI.
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import logging
from typing import List, Dict, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CategoriesScraper:
    """
    A scraper for extracting available categories from Kaspi.kz
    """
    
    def __init__(self):
        """Initialize the categories scraper."""
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def scrape_categories(self) -> List[Dict]:
        """
        Scrape all available categories from Kaspi.kz
        
        Returns:
            List of category dictionaries with name, code, and url
        """
        url = 'https://kaspi.kz/shop/c/categories/'
        logger.info(f"Scraping categories from: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Get all category links
            category_links = soup.find_all('a', href=re.compile(r'/shop/c/[^/]+/?$'))
            
            categories = []
            seen_urls = set()
            
            for link in category_links:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                
                # Skip duplicates and empty categories
                if href not in seen_urls and text and text != 'Все категории':
                    seen_urls.add(href)
                    
                    # Extract category code from URL
                    category_code = href.replace('/shop/c/', '').replace('/', '')
                    
                    # Categorize as main or sub based on common patterns
                    category_type = self._categorize_category(text)
                    
                    categories.append({
                        'name': text,
                        'code': category_code,
                        'url': f'https://kaspi.kz{href}',
                        'type': category_type,
                        'display_name': self._clean_display_name(text)
                    })
            
            # Sort categories: main categories first, then subcategories alphabetically
            categories.sort(key=lambda x: (x['type'] != 'main', x['display_name']))
            
            logger.info(f"Successfully scraped {len(categories)} categories")
            return categories
            
        except requests.RequestException as e:
            logger.error(f"Error fetching categories: {e}")
            return []
        except Exception as e:
            logger.error(f"Error parsing categories: {e}")
            return []
    
    def _categorize_category(self, name: str) -> str:
        """
        Determine if a category is a main category or subcategory
        
        Args:
            name: Category name
            
        Returns:
            'main' or 'sub'
        """
        name_lower = name.lower()
        
        # Main category indicators
        main_indicators = [
            'товары', 'техника', 'одежда', 'красота', 'спорт', 'дом', 'авто', 
            'компьютер', 'мебель', 'детские', 'канцелярские', 'сантехника',
            'электроника', 'бытовая', 'строительство', 'ремонт'
        ]
        
        # Check if it's a main category
        if any(indicator in name_lower for indicator in main_indicators):
            return 'main'
        
        return 'sub'
    
    def _clean_display_name(self, name: str) -> str:
        """
        Clean category name for better display
        
        Args:
            name: Original category name
            
        Returns:
            Cleaned display name
        """
        # Remove common prefixes/suffixes that make names too long
        name = name.replace('Товары для ', '')
        name = name.replace('Техника и оборудование для ', '')
        name = name.replace('Аксессуары для ', '')
        
        return name
    
    def get_popular_categories(self) -> List[Dict]:
        """
        Get a curated list of popular categories for quick access
        
        Returns:
            List of popular category dictionaries
        """
        popular_codes = [
            'smartphones', 'headphones', 'portable%20speakers', 'laptops',
            'women%20fashion', 'men%20fashion', 'beauty%20care', 'home',
            'child%20goods', 'car%20goods', 'watches', 'perfumes'
        ]
        
        all_categories = self.scrape_categories()
        popular = []
        
        for category in all_categories:
            if category['code'] in popular_codes:
                popular.append(category)
        
        return popular
    
    def save_categories(self, filename: str = '/tmp/categories.json'):
        """
        Scrape and save categories to a JSON file
        
        Args:
            filename: Output filename
        """
        categories = self.scrape_categories()
        
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(categories, f, ensure_ascii=False, indent=2)
            logger.info(f"Categories saved to {filename}")
        except Exception as e:
            logger.error(f"Error saving categories: {e}")


def main():
    """Test the categories scraper"""
    scraper = CategoriesScraper()
    categories = scraper.scrape_categories()
    
    print(f"Found {len(categories)} categories")
    
    # Show main categories
    main_cats = [c for c in categories if c['type'] == 'main']
    sub_cats = [c for c in categories if c['type'] == 'sub']
    
    print(f"\nMain Categories ({len(main_cats)}):")
    for cat in main_cats[:10]:
        print(f"  • {cat['display_name']} ({cat['code']})")
    
    print(f"\nSubcategories ({len(sub_cats)}):")
    for cat in sub_cats[:10]:
        print(f"  • {cat['display_name']} ({cat['code']})")
    
    # Save to file
    scraper.save_categories()


if __name__ == "__main__":
    main()
