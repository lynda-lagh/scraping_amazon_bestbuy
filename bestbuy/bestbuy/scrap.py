from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import json
import pandas as pd
import time
import random
import re
from datetime import datetime

class BestBuyReviewScraper:
    def __init__(self):
        self.setup_driver()
    
    def setup_driver(self):
        """Setup Chrome WebDriver with anti-detection measures"""
        chrome_options = Options()
        
        # Comment out headless mode to see what's happening
        # chrome_options.add_argument('--headless')
        
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--start-maximized')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        # Disable automation flags
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            
            # Execute script to hide webdriver property
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    })
                '''
            })
            
            print("✓ Chrome WebDriver initialized successfully")
        except Exception as e:
            print(f"✗ Error setting up Chrome WebDriver: {e}")
            raise
    
    def human_like_scroll(self):
        """Simulate human-like scrolling"""
        total_height = self.driver.execute_script("return document.body.scrollHeight")
        viewport_height = self.driver.execute_script("return window.innerHeight")
        
        current_position = 0
        while current_position < total_height:
            scroll_amount = random.randint(300, 700)
            current_position += scroll_amount
            
            self.driver.execute_script(f"window.scrollTo(0, {current_position});")
            time.sleep(random.uniform(0.3, 0.8))
        
        time.sleep(1)
    
    def wait_for_page_load(self, timeout=20):
        """Wait for page to fully load"""
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            time.sleep(3)  # Additional wait for dynamic content
            return True
        except Exception as e:
            print(f"Page load timeout: {e}")
            return False
    
    def find_reviews_url_from_product_page(self, product_url):
        """Navigate to product page and find the actual SKU/reviews link"""
        print(f"\n{'='*60}")
        print("Loading product page to find correct reviews URL...")
        print(f"{'='*60}")
        
        self.driver.get(product_url)
        self.wait_for_page_load()
        
        # Scroll to reviews section
        self.human_like_scroll()
        
        # Try to find "See All Customer Reviews" button or link
        try:
            # Method 1: Look for the See All button
            see_all_buttons = self.driver.find_elements(By.XPATH, 
                "//*[contains(text(), 'See All Customer Reviews') or contains(text(), 'See all reviews')]")
            
            if see_all_buttons:
                print(f"✓ Found 'See All Reviews' button")
                # Get the href or click it
                parent_link = see_all_buttons[0].find_element(By.XPATH, "./ancestor::a")
                reviews_url = parent_link.get_attribute('href')
                if reviews_url:
                    print(f"✓ Reviews URL: {reviews_url}")
                    return reviews_url
            
            # Method 2: Look for any link with /reviews/ in URL
            review_links = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/site/reviews/')]")
            if review_links:
                reviews_url = review_links[0].get_attribute('href')
                print(f"✓ Found reviews link: {reviews_url}")
                return reviews_url
            
            # Method 3: Extract SKU from page and construct URL
            # Look for SKU in the page
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            
            # Try to find SKU in various places
            sku_patterns = [
                r'"sku":"(\d+)"',
                r'"skuId":"(\d+)"',
                r'sku=(\d+)',
                r'/(\d{7,})[/?]'
            ]
            
            page_source = self.driver.page_source
            for pattern in sku_patterns:
                matches = re.findall(pattern, page_source)
                if matches:
                    sku = matches[0]
                    print(f"✓ Found SKU: {sku}")
                    
                    # Try to extract product slug from URL
                    url_parts = product_url.split('/')
                    if 'product' in url_parts:
                        idx = url_parts.index('product')
                        product_slug = url_parts[idx + 1] if idx + 1 < len(url_parts) else 'product'
                    else:
                        product_slug = 'product'
                    
                    reviews_url = f"https://www.bestbuy.com/site/reviews/{product_slug}/{sku}"
                    print(f"✓ Constructed reviews URL: {reviews_url}")
                    return reviews_url
            
            print("✗ Could not find reviews URL")
            return None
            
        except Exception as e:
            print(f"✗ Error finding reviews URL: {e}")
            return None
    
    def extract_detailed_review(self, review_element):
        """Extract detailed information from a single review element"""
        review_data = {}
        
        try:
            html = review_element.get_attribute('outerHTML')
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract author name - multiple possible selectors
            author = soup.find('span', class_=lambda x: x and 'author' in str(x).lower())
            if not author:
                author = soup.find(class_=lambda x: x and 'author' in str(x).lower())
            if author:
                review_data['author'] = author.get_text(strip=True)
            
            # Extract rating
            rating_text = soup.find(['p', 'span'], class_=lambda x: x and 'visually-hidden' in str(x))
            if rating_text and 'out of' in rating_text.get_text():
                review_data['rating'] = rating_text.get_text(strip=True)
            else:
                # Try to extract from aria-label
                rating_elem = soup.find(attrs={'aria-label': re.compile(r'Rated.*out of.*stars', re.I)})
                if rating_elem:
                    review_data['rating'] = rating_elem.get('aria-label')
            
            # Extract review title
            title = soup.find(['h4', 'h3'], class_=lambda x: x and 'title' in str(x).lower())
            if title:
                review_data['title'] = title.get_text(strip=True)
            
            # Extract posted date
            posted_time = soup.find('time')
            if posted_time:
                review_data['posted_date'] = posted_time.get_text(strip=True)
                review_data['posted_date_full'] = posted_time.get('title', '')
            
            # Extract ownership duration
            ownership = soup.find(string=re.compile(r'Owned for', re.I))
            if ownership:
                review_data['owned_duration'] = ownership.strip()
            
            # Extract verified purchase status
            verified = soup.find(string=re.compile(r'Verified Purchase', re.I))
            review_data['verified_purchase'] = verified is not None
            
            # Extract pros
            features_div = soup.find('div', class_=lambda x: x and 'features' in str(x))
            if features_div:
                pros_list = []
                # Look for mentions-list or similar
                mentions = features_div.find_all('span')
                for span in mentions:
                    text = span.get_text(strip=True)
                    if text and len(text) > 1 and text not in ['Pros', 'mentioned', ':', ',', '(', ')']:
                        # Remove numbers in parentheses
                        text = re.sub(r'\s*\(\d+\)\s*', '', text)
                        if text:
                            pros_list.append(text)
                if pros_list:
                    review_data['pros'] = ', '.join(list(set(pros_list)))  # Join as string for Excel
            
            # Extract review body text
            review_paragraphs = soup.find_all('p', class_=lambda x: x and ('white-space' in str(x) or 'body' in str(x)))
            review_texts = []
            for p in review_paragraphs:
                text = p.get_text(strip=True)
                if len(text) > 50:  # Only substantial text
                    review_texts.append(text)
            
            if review_texts:
                review_data['review_text'] = ' '.join(review_texts)
            
            # Extract recommendation status
            recommendation = soup.find(string=re.compile(r'would.*recommend', re.I))
            if recommendation:
                rec_text = recommendation.lower()
                review_data['would_recommend'] = 'would' in rec_text and 'not' not in rec_text
            
            return review_data if len(review_data) > 2 else None
            
        except Exception as e:
            print(f"Error extracting review: {e}")
            return None
    
    def save_to_excel(self, data, filename='bestbuy_reviews_final.xlsx'):
        """Save data to Excel file with formatting"""
        if not data:
            return
        
        try:
            df = pd.DataFrame(data)
            
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Reviews')
                
                # Get the worksheet
                worksheet = writer.sheets['Reviews']
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            if cell.value:
                                max_length = max(max_length, len(str(cell.value)))
                        except:
                            pass
                    
                    adjusted_width = min(max_length + 2, 50)  # Max width of 50
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"✓ Excel updated: {filename} ({len(data)} reviews)")
        except PermissionError:
            print(f"⚠ Warning: {filename} is open. Close it to update. Data saved to JSON.")
        except Exception as e:
            print(f"✗ Error saving Excel: {e}")
    
    def scrape_reviews_page(self, url, current_page_num=1):
        """Scrape all reviews from a reviews page"""
        print(f"\n{'='*60}")
        print(f"Loading: {url}")
        print(f"{'='*60}")
        
        try:
            self.driver.get(url)
            
            if not self.wait_for_page_load():
                print("Page failed to load properly")
                return [], None
            
            print("✓ Page loaded successfully")
            
            # Check if we're on the right page
            if "reviews" not in self.driver.current_url.lower():
                print("⚠ Warning: Not on reviews page!")
                print(f"Current URL: {self.driver.current_url}")
            
            # Scroll to load all content
            print("Scrolling page...")
            self.human_like_scroll()
            
            # Wait a bit more for dynamic content
            time.sleep(2)
            
            reviews = []
            
            # Try multiple selectors for review items
            selectors = [
                "li[class*='review-item']",
                "li.review-item",
                "div[class*='review-item']",
                "[class*='review'][class*='item']"
            ]
            
            review_elements = []
            for selector in selectors:
                review_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if review_elements:
                    print(f"✓ Found {len(review_elements)} reviews using selector: {selector}")
                    break
            
            if not review_elements:
                print("✗ No review elements found with any selector")
                print("\nPage title:", self.driver.title)
                print("Current URL:", self.driver.current_url)
                
                # Save page source for debugging
                with open('page_source.html', 'w', encoding='utf-8') as f:
                    f.write(self.driver.page_source)
                print("✓ Page source saved to 'page_source.html' for debugging")
                
                return [], None
            
            for idx, element in enumerate(review_elements, 1):
                print(f"Processing review {idx}/{len(review_elements)}...", end=' ')
                review_data = self.extract_detailed_review(element)
                
                if review_data:
                    reviews.append(review_data)
                    print("✓")
                else:
                    print("✗")
            
            # Find next page button
            next_page_url = None
            try:
                # Try to find pagination info to check if there are more pages
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                
                # Look for page numbers to determine if we're on last page
                page_numbers = soup.find_all('li', class_=lambda x: x and 'page' in str(x))
                max_page_num = current_page_num
                
                for page_li in page_numbers:
                    try:
                        page_link = page_li.find('a')
                        if page_link and 'page=' in str(page_link.get('href', '')):
                            # Extract page number from href
                            href = page_link.get('href', '')
                            page_matches = re.findall(r'page=(\d+)', href)
                            if page_matches:
                                page_val = int(page_matches[-1])  # Get last occurrence
                                max_page_num = max(max_page_num, page_val)
                    except:
                        pass
                
                print(f"\nDetected: Current page {current_page_num}, Max page seen: {max_page_num}")
                
                # Look for next button
                next_selectors = [
                    "li.page.next a",
                    "li[class*='next'] a",
                    "a[title*='next' i]",
                    "a[aria-label*='next' i]"
                ]
                
                for selector in next_selectors:
                    next_buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if next_buttons:
                        button = next_buttons[0]
                        
                        # Check if button is disabled
                        try:
                            parent_li = button.find_element(By.XPATH, "./..")
                            parent_class = parent_li.get_attribute('class') or ''
                            
                            is_disabled = (
                                'disabled' in parent_class.lower() or
                                parent_li.get_attribute('aria-disabled') == 'true' or
                                button.get_attribute('aria-disabled') == 'true'
                            )
                        except:
                            is_disabled = False
                        
                        if not is_disabled:
                            href = button.get_attribute('href')
                            if href:
                                # Clean up the URL - remove duplicate page parameters
                                from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
                                parsed = urlparse(href)
                                params = parse_qs(parsed.query)
                                
                                # Keep only the last page parameter if multiple exist
                                if 'page' in params:
                                    # Get the highest page number
                                    page_vals = [int(p) for p in params['page'] if p.isdigit()]
                                    if page_vals:
                                        params['page'] = [str(max(page_vals))]
                                
                                # Reconstruct URL
                                clean_query = urlencode(params, doseq=True)
                                next_page_url = urlunparse((
                                    parsed.scheme, parsed.netloc, parsed.path,
                                    parsed.params, clean_query, parsed.fragment
                                ))
                                
                                if next_page_url != url:
                                    print(f"✓ Found next page button")
                                    break
                                else:
                                    print(f"✗ Next URL same as current (last page)")
                                    next_page_url = None
                        else:
                            print(f"✗ Next button is disabled (last page)")
                            
            except Exception as e:
                print(f"\n✗ Error finding next page: {e}")
                import traceback
                traceback.print_exc()
            
            return reviews, next_page_url
            
        except Exception as e:
            print(f"Error scraping page: {e}")
            import traceback
            traceback.print_exc()
            return [], None
    
    def scrape_product(self, product_url):
        """Main method to scrape all reviews from a product"""
        print(f"\n{'#'*60}")
        print(f"STARTING SCRAPE")
        print(f"{'#'*60}")
        print(f"Product URL: {product_url}")
        
        # Step 1: Navigate to product page and find reviews URL
        reviews_url = self.find_reviews_url_from_product_page(product_url)
        
        if not reviews_url:
            print("\n✗ Could not find reviews URL. Trying direct construction...")
            # Last resort - try direct URL construction
            sku = product_url.rstrip('/').split('/')[-1]
            product_parts = product_url.split('/')
            if 'product' in product_parts:
                idx = product_parts.index('product')
                product_name = product_parts[idx + 1] if idx + 1 < len(product_parts) else ''
            else:
                product_name = ''
            
            if product_name and sku:
                reviews_url = f"https://www.bestbuy.com/site/reviews/{product_name}/{sku}"
                print(f"Trying constructed URL: {reviews_url}")
            else:
                print("✗ Cannot construct reviews URL")
                return []
        
        all_reviews = []
        page_num = 1
        current_url = reviews_url
        
        while current_url and page_num <= 100:
            print(f"\n{'='*60}")
            print(f"PAGE {page_num}")
            print(f"{'='*60}")
            
            page_reviews, next_url = self.scrape_reviews_page(current_url, page_num)
            
            if page_reviews:
                all_reviews.extend(page_reviews)
                print(f"\n✓ Collected {len(page_reviews)} reviews from page {page_num}")
                print(f"✓ Total so far: {len(all_reviews)} reviews")
                
                # Save after each page - only update the final Excel file
                print(f"\n Updating files after page {page_num}...")
                self.save_to_excel(all_reviews)
            else:
                print(f"\n✗ No reviews collected from page {page_num}")
                if page_num == 1:
                    print("⚠ First page returned no reviews")
                    self.driver.save_screenshot('debug_screenshot.png')
                    print("Screenshot saved as 'debug_screenshot.png'")
                break
            
            if next_url and next_url != current_url:
                current_url = next_url
                page_num += 1
                
                delay = random.uniform(3, 6)
                print(f"\n Waiting {delay:.1f} seconds before next page...")
                time.sleep(delay)
            else:
                if next_url == current_url:
                    print(f"\n⚠ Next URL is same as current (likely last page)")
                else:
                    print(f"\n✓ Reached last page (no next button found)")
                break
        
        print(f"\n{'#'*60}")
        print(f"SCRAPING COMPLETE")
        print(f"{'#'*60}")
        print(f"Total reviews collected: {len(all_reviews)}")
        print(f"Total pages scraped: {page_num}")
        
        return all_reviews
    
    def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'driver'):
            self.driver.quit()
            print("\n✓ Browser closed")

def main():
    scraper = None
    try:
        scraper = BestBuyReviewScraper()
        
        product_url = "https://www.bestbuy.com/product/amazon-echo-4th-gen-with-premium-sound-smart-home-hub-and-alexa-twilight-blue/J395ST4QC9"
        
        reviews = scraper.scrape_product(product_url)
        
        if reviews:
            # Final save
            print(f"\n{'='*60}")
            print("FINAL SAVE")
            print(f"{'='*60}")
            self.save_to_excel(reviews)
            
            print(f"\n{'='*60}")
            print("EXAMPLE REVIEW:")
            print(f"{'='*60}")
            print(json.dumps(reviews[0], indent=2))
            
            print(f"\n{'='*60}")
            print("STATISTICS:")
            print(f"{'='*60}")
            print(f"Total reviews: {len(reviews)}")
            verified = sum(1 for r in reviews if r.get('verified_purchase'))
            print(f"Verified purchases: {verified}")
            with_text = sum(1 for r in reviews if r.get('review_text'))
            print(f"Reviews with text: {with_text}")
            
            # Show rating distribution
            ratings = {}
            for r in reviews:
                rating_str = r.get('rating', 'Unknown')
                ratings[rating_str] = ratings.get(rating_str, 0) + 1
            
            print(f"\n{'='*60}")
            print("RATING DISTRIBUTION:")
            print(f"{'='*60}")
            for rating, count in sorted(ratings.items(), reverse=True):
                print(f"{rating}: {count} reviews")
        else:
            print("\n⚠ No reviews were collected")
            print("\nCheck 'page_source.html' and 'debug_screenshot.png' for debugging")
    
    except KeyboardInterrupt:
        print("\n\n⚠ Scraping interrupted by user")
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if scraper:
            scraper.cleanup()

if __name__ == "__main__":
    main()