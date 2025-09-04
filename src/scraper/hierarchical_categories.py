"""
Hierarchical Categories Scraper for Kaspi.kz

This module builds a complete category hierarchy by analyzing the sidebar navigation
on category pages to understand parent-child relationships.
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import time
from typing import Dict, List, Set
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HierarchicalCategoryScraper:
    """Scraper that builds the complete category hierarchy"""
    
    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        self.visited_urls: Set[str] = set()
        self.category_tree: Dict = {}
    
    def get_page(self, url: str) -> BeautifulSoup:
        """Fetch a page with caching"""
        if url in self.visited_urls:
            return None
            
        try:
            logger.info(f"Fetching: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            self.visited_urls.add(url)
            time.sleep(self.delay)
            
            return BeautifulSoup(response.content, 'html.parser')
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_sidebar_categories(self, soup: BeautifulSoup) -> List[Dict]:
        """Extract categories from the sidebar navigation"""
        categories = []
        
        # Look for sidebar/filter sections with category links
        potential_sidebars = soup.find_all(['div', 'aside', 'nav'], 
                                         class_=re.compile(r'filter|sidebar|nav|category', re.I))
        
        for sidebar in potential_sidebars:
            category_links = sidebar.find_all('a', href=re.compile(r'/shop/c/[^/]+/?$'))
            
            # Skip if too few links (probably not a category sidebar)
            if len(category_links) < 5:
                continue
            
            logger.info(f"Found sidebar with {len(category_links)} category links")
            
            for link in category_links:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                
                if text and href and text != 'Все категории':
                    category_code = href.replace('/shop/c/', '').replace('/', '')
                    
                    categories.append({
                        'name': text,
                        'code': category_code,
                        'url': f'https://kaspi.kz{href}',
                        'level': self._guess_level_from_context(link)
                    })
            
            # If we found a good sidebar, use it and break
            if categories:
                break
        
        return categories
    
    def _guess_level_from_context(self, link_element) -> int:
        """Guess the hierarchy level based on HTML structure"""
        level = 0
        parent = link_element.parent
        
        # Count nested list levels or indentation
        while parent:
            if parent.name in ['ul', 'ol']:
                level += 1
            elif parent.name == 'div':
                # Check for indentation classes
                classes = parent.get('class', [])
                class_str = ' '.join(classes).lower()
                if any(word in class_str for word in ['indent', 'nested', 'sub', 'child']):
                    level += 1
            
            parent = parent.parent
            if level > 5:  # Prevent infinite loops
                break
        
        return min(level, 4)  # Cap at 4 levels
    
    def build_hierarchy_from_main_page(self) -> Dict:
        """Build initial hierarchy from the main categories page"""
        main_url = "https://kaspi.kz/shop/c/categories/"
        soup = self.get_page(main_url)
        
        if not soup:
            return {}
        
        # Get all category links from main page
        category_links = soup.find_all('a', href=re.compile(r'/shop/c/[^/]+/?$'))
        
        hierarchy = {}
        
        for link in category_links:
            href = link.get('href', '')
            text = link.get_text(strip=True)
            
            if text and href and text != 'Все категории':
                category_code = href.replace('/shop/c/', '').replace('/', '')
                
                hierarchy[category_code] = {
                    'name': text,
                    'code': category_code,
                    'url': f'https://kaspi.kz{href}',
                    'level': 0,
                    'children': {}
                }
        
        return hierarchy
    
    def discover_subcategories(self, category_data: Dict, max_depth: int = 3) -> Dict:
        """Recursively discover subcategories"""
        if category_data['level'] >= max_depth:
            return category_data
        
        soup = self.get_page(category_data['url'])
        if not soup:
            return category_data
        
        # Extract subcategories from sidebar
        subcategories = self.extract_sidebar_categories(soup)
        
        # Better filtering logic for parent-child relationships
        current_code = category_data['code']
        current_name = category_data['name'].lower()
        filtered_subcategories = []
        
        for sub_cat in subcategories:
            # Skip if it's the same as current category
            if sub_cat['code'] == current_code:
                continue
            
            # Skip if it's a parent/sibling (appears earlier in breadcrumb)
            sub_name = sub_cat['name'].lower()
            
            # Simple heuristic: if subcategory name contains current category name,
            # or if it's more specific (longer URL path), it's likely a child
            is_child = (
                current_name in sub_name or 
                len(sub_cat['code']) > len(current_code) or
                sub_cat['level'] > category_data['level']
            )
            
            if is_child:
                filtered_subcategories.append(sub_cat)
        
        # Add children to hierarchy (limit to prevent too many requests)
        unique_subcategories = []
        seen_codes = set()
        
        for sub_cat in filtered_subcategories:
            if sub_cat['code'] not in seen_codes:
                seen_codes.add(sub_cat['code'])
                unique_subcategories.append(sub_cat)
        
        for sub_cat in unique_subcategories[:8]:  # Limit to 8 children max
            sub_cat['level'] = category_data['level'] + 1
            sub_cat['children'] = {}  # Initialize children dict
            category_data['children'][sub_cat['code']] = sub_cat
            
            # Recursively discover deeper levels (but be more conservative)
            if sub_cat['level'] < max_depth and len(unique_subcategories) <= 5:
                category_data['children'][sub_cat['code']] = self.discover_subcategories(sub_cat, max_depth)
        
        return category_data
    
    def build_complete_hierarchy(self, max_categories: int = 10, max_depth: int = 3) -> Dict:
        """Build the complete category hierarchy"""
        logger.info("Building complete category hierarchy...")
        
        # Start with main categories
        hierarchy = self.build_hierarchy_from_main_page()
        
        # Discover subcategories for each main category
        main_categories = list(hierarchy.keys())[:max_categories]  # Limit for testing
        
        for i, cat_code in enumerate(main_categories):
            logger.info(f"Discovering subcategories for {hierarchy[cat_code]['name']} ({i+1}/{len(main_categories)})")
            hierarchy[cat_code] = self.discover_subcategories(hierarchy[cat_code], max_depth)
        
        return hierarchy
    
    def print_hierarchy(self, hierarchy: Dict, max_depth: int = 3):
        """Print the hierarchy in a readable format"""
        def print_category(cat_data: Dict, indent: int = 0):
            if indent > max_depth:
                return
                
            prefix = "  " * indent
            name = cat_data['name']
            children_count = len(cat_data.get('children', {}))
            
            print(f"{prefix}- {name} ({children_count} children)")
            
            # Print children
            for child_code, child_data in cat_data.get('children', {}).items():
                print_category(child_data, indent + 1)
        
        for cat_code, cat_data in hierarchy.items():
            print_category(cat_data)
    
    def save_hierarchy(self, hierarchy: Dict, filename: str = '/tmp/hierarchical_categories.json'):
        """Save hierarchy to JSON file"""
        try:
            import os
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            
            # Add metadata
            output_data = {
                'metadata': {
                    'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'total_categories': self._count_total_categories(hierarchy),
                    'max_depth': self._calculate_max_depth(hierarchy),
                    'source': 'kaspi.kz'
                },
                'categories': hierarchy
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            logger.info(f"Hierarchy saved to {filename}")
        except Exception as e:
            logger.error(f"Error saving hierarchy: {e}")
    
    def _count_total_categories(self, hierarchy: Dict) -> int:
        """Count total categories in hierarchy"""
        def count_recursive(categories):
            total = len(categories)
            for cat_data in categories.values():
                total += count_recursive(cat_data.get('children', {}))
            return total
        
        return count_recursive(hierarchy)
    
    def _calculate_max_depth(self, hierarchy: Dict) -> int:
        """Calculate maximum depth of hierarchy"""
        def max_depth_recursive(categories, current_depth=0):
            if not categories:
                return current_depth
            
            max_depth = current_depth
            for cat_data in categories.values():
                child_depth = max_depth_recursive(cat_data.get('children', {}), current_depth + 1)
                max_depth = max(max_depth, child_depth)
            
            return max_depth
        
        return max_depth_recursive(hierarchy)
    
    @staticmethod
    def load_hierarchy(filename: str = '/tmp/hierarchical_categories.json') -> Dict:
        """Load hierarchy from JSON file"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle both old and new format
            if 'categories' in data:
                logger.info(f"Loaded hierarchy with {data['metadata']['total_categories']} categories")
                return data['categories']
            else:
                # Old format
                logger.info(f"Loaded hierarchy (old format)")
                return data
                
        except FileNotFoundError:
            logger.warning(f"Hierarchy file not found: {filename}")
            return {}
        except Exception as e:
            logger.error(f"Error loading hierarchy: {e}")
            return {}


def main():
    """Test the hierarchical scraper"""
    scraper = HierarchicalCategoryScraper(delay=2.0)
    
    # Test with just a few categories first
    hierarchy = scraper.build_complete_hierarchy(max_categories=3, max_depth=2)
    
    print("\\n=== DISCOVERED HIERARCHY ===")
    scraper.print_hierarchy(hierarchy)
    
    # Save to file
    scraper.save_hierarchy(hierarchy)


if __name__ == "__main__":
    main()
