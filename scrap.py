import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Check for openpyxl for Excel export
try:
    import openpyxl
except ImportError:
    print("Warning: openpyxl not installed. Excel export will not work.")
    print("Install with: pip install openpyxl")

class AmazonReviewScraper:
    def __init__(self, asin="B09B94RL1R"):
        """
        Initialize the scraper
        asin: Amazon Standard Identification Number (the product ID)
        """
        self.asin = asin
        # Use the proper URL format with all required parameters
        self.base_url = f"https://www.amazon.com/product-reviews/{asin}/ref=cm_cr_dp_d_show_all_btm?ie=UTF8&reviewerType=all_reviews"
        self.reviews = []
        
    def scrape_reviews_selenium(self, max_pages=10, start_from_product_page=False, save_after_each_page=True, output_prefix='amazon_reviews'):
        """
        Scrape reviews using Selenium for JavaScript rendering
        save_after_each_page: If True, saves progress after each page
        output_prefix: Filename prefix for incremental saves
        """
        options = webdriver.ChromeOptions()
        # Temporarily disable headless mode to see what Amazon shows
        # options.add_argument('--headless')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--start-maximized')
        
        # Set a user agent to mimic a real browser
        user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        options.add_argument(f'user-agent={user_agent}')
        
        driver = webdriver.Chrome(options=options)
        
        # Modify navigator.webdriver to avoid detection
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {
            "userAgent": user_agent
        })
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        try:
            # If starting from product page, navigate there first and click "See all reviews"
            if start_from_product_page:
                product_url = f"https://www.amazon.com/dp/{self.asin}"
                print(f"Starting from product page: {product_url}")
                driver.get(product_url)
                time.sleep(3)
                
                # Try to click "See all reviews" link
                try:
                    see_all_link = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "a[data-hook='see-all-reviews-link-foot']"))
                    )
                    print("Clicking 'See all reviews' link...")
                    see_all_link.click()
                    time.sleep(3)
                    print("Navigated to all reviews page")
                except Exception as e:
                    print(f"Could not click 'See all reviews' link: {e}")
                    print("Navigating directly to reviews page...")
                    driver.get(self.base_url)
                    time.sleep(3)
            
            page_num = 1
            already_on_page = False  # Flag to track if we already navigated via Next button
            
            while page_num <= max_pages:
                print(f"\n{'#'*60}")
                print(f"### LOOP ITERATION: page_num = {page_num}")
                print(f"{'#'*60}")
                
                # Determine the URL for this page
                if page_num == 1:
                    url = self.base_url
                else:
                    url = f"{self.base_url}&pageNumber={page_num}"
                
                print(f"DEBUG: Constructed URL for page {page_num}: {url}")
                print(f"DEBUG: already_on_page flag = {already_on_page}")
                
                # Only navigate if we haven't already navigated via Next button
                if not already_on_page:
                    if page_num == 1 and not start_from_product_page:
                        # Page 1 uses base URL (already has proper parameters)
                        print(f"Scraping page {page_num}...")
                        driver.get(url)
                    elif page_num > 1:
                        print(f"\nScraping page {page_num}...")
                        driver.get(url)
                    else:
                        print(f"Scraping page {page_num}...")
                else:
                    print(f"DEBUG: Skipping navigation - already on page {page_num} from Next button")
                    already_on_page = False  # Reset flag
                
                print(f"Page loaded. URL: {driver.current_url}")
                
                # Check if redirected to login page
                if "ap/signin" in driver.current_url or "ap_signin" in driver.current_url or "ap/cvf" in driver.current_url:
                    print("Login page detected! Filling in email...")
                    try:
                        # Wait for email input field - try different possible IDs
                        email_input = None
                        for email_id in ["ap_email", "ap_email_login", "email"]:
                            try:
                                email_input = WebDriverWait(driver, 5).until(
                                    EC.presence_of_element_located((By.ID, email_id))
                                )
                                print(f"Found email field with ID: {email_id}")
                                break
                            except:
                                continue
                        
                        if email_input:
                            email_input.clear()
                            email_input.send_keys("isammlyndalagh@gmail.com")
                            print("Email entered: isammlyndalagh@gmail.com")
                        else:
                            print("Could not find email input field")
                            raise Exception("Email field not found")
                        
                        # Try to find and click Continue button
                        try:
                            continue_btn = driver.find_element(By.ID, "continue")
                            continue_btn.click()
                            print("Clicked Continue button")
                            time.sleep(3)
                            
                            # Wait for password field and fill it
                            print("Waiting for password field...")
                            password_input = None
                            for pwd_id in ["ap_password", "password"]:
                                try:
                                    password_input = WebDriverWait(driver, 5).until(
                                        EC.presence_of_element_located((By.ID, pwd_id))
                                    )
                                    print(f"Found password field with ID: {pwd_id}")
                                    break
                                except:
                                    continue
                            
                            if password_input:
                                password_input.clear()
                                password_input.send_keys("123456789")
                                print("Password entered")
                                
                                # Click Sign In button
                                time.sleep(1)
                                try:
                                    signin_btn = driver.find_element(By.ID, "signInSubmit")
                                    signin_btn.click()
                                    print("Clicked Sign In button")
                                    time.sleep(5)
                                    
                                    # Check if 2FA or other verification is needed
                                    if "ap/cvf" in driver.current_url or "ap/mfa" in driver.current_url:
                                        print("\n" + "="*50)
                                        print("2FA/Verification required!")
                                        print("Please complete the verification manually")
                                        print("="*50 + "\n")
                                        input("Press Enter after verification is complete...")
                                    
                                    print("Login successful! Returning to reviews page...")
                                    driver.get(url)  # Return to the original reviews page
                                    time.sleep(3)
                                    
                                except Exception as e:
                                    print(f"Could not click Sign In button: {e}")
                                    input("Please complete login manually and press Enter...")
                            else:
                                print("Password field not found")
                                input("Please enter password manually and press Enter...")
                            
                        except:
                            print("\nPlease click Continue and complete login manually...")
                            input("Press Enter after you've logged in and are on the reviews page...")
                    
                    except Exception as e:
                        print(f"Could not auto-fill email. Please login manually. Error: {e}")
                        input("Press Enter after you've logged in and are on the reviews page...")
                
                # Wait for the page to load reviews
                print("Waiting for reviews to load...")
                try:
                    # Wait for the reviews header or review list container
                    WebDriverWait(driver, 15).until(
                        EC.any_of(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "h3[data-hook='arp-local-reviews-header']")),
                            EC.presence_of_element_located((By.ID, "cm_cr-review_list")),
                            EC.presence_of_element_located((By.CSS_SELECTOR, "h3[data-hook='dp-local-reviews-header']"))
                        )
                    )
                    print("Reviews section header found!")
                    
                    # Give extra time for reviews to render
                    time.sleep(2)
                    
                    # Now check if reviews are present
                    try:
                        WebDriverWait(driver, 5).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "li[data-hook='review']"))
                        )
                        print("Individual reviews loaded successfully!")
                    except:
                        print("Warning: Review section found but no individual reviews detected yet")
                        
                except Exception as e:
                    print(f"Timeout waiting for review list on page {page_num}. Error: {str(e)}")
                    print(f"Current page title: {driver.title}")
                    # Save page for debugging
                    with open(f'debug_page_{page_num}.html', 'w', encoding='utf-8') as f:
                        f.write(driver.page_source)
                    print(f"Page source saved to debug_page_{page_num}.html")
                    # Don't break - try to scrape anyway
                    print("Attempting to scrape anyway...")
                
                # Check for captcha
                if "enter the characters you see below" in driver.page_source.lower():
                    print("CAPTCHA detected! Please solve it manually in the browser window...")
                    input("Press Enter after solving the CAPTCHA to continue...")
                
                # Additional wait for dynamic content
                time.sleep(3)
                
                # Scroll to load dynamic content
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
                time.sleep(2)
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                
                # Find all review containers - try multiple selectors based on actual HTML structure
                print("Searching for review elements...")
                # Reviews are in <li> elements with data-hook="review"
                review_elements = soup.find_all('li', {'data-hook': 'review'})
                print(f"Found {len(review_elements)} reviews with li[data-hook='review']")
                
                if not review_elements:
                    # Try alternative selector
                    review_elements = soup.select('div[data-hook="review"]')
                    print(f"Found {len(review_elements)} reviews with div[data-hook='review']")
                
                if not review_elements:
                    # Last fallback
                    review_elements = soup.select('div.card-padding')
                    print(f"Found {len(review_elements)} reviews with class='card-padding'")
                
                if not review_elements:
                    print(f"No reviews found on page {page_num}. Page source saved for debugging.")
                    with open(f'page_{page_num}_source.html', 'w', encoding='utf-8') as f:
                        f.write(driver.page_source)
                    break
                
                # Check for duplicate page by comparing reviewer names
                # Extract first 3 reviewers from current page to check
                current_page_reviewers = []
                for i in range(min(3, len(review_elements))):
                    review_data = self._extract_review_data(review_elements[i])
                    if review_data:
                        current_page_reviewers.append(review_data.get('reviewer_name', ''))
                
                if current_page_reviewers:
                    print(f"🔍 First reviewer on this page: '{current_page_reviewers[0]}'")
                
                # Check if this is a duplicate page (check if first 3 reviewers already exist)
                if page_num > 1 and self.reviews and current_page_reviewers:
                    # Check if the first 3 reviewers from current page already exist in our collection
                    existing_reviewers = [r.get('reviewer_name', '') for r in self.reviews]
                    
                    # Count how many of the current page's first 3 reviewers we've already seen
                    duplicates_found = sum(1 for reviewer in current_page_reviewers if reviewer in existing_reviewers)
                    
                    print(f"🔍 Pre-check: {duplicates_found}/{len(current_page_reviewers)} of first reviewers already seen")
                    
                    # Note: Don't stop here - Amazon might show some overlap but also new reviews
                    # We'll check after extraction if we got 0 new reviews
                    if duplicates_found >= len(current_page_reviewers):
                        print(f"   ⚠ All first {duplicates_found} reviewers are duplicates")
                        print(f"   → Will still scan all reviews to check for any new ones...")
                    else:
                        print(f"   ✓ Found {len(current_page_reviewers) - duplicates_found} new reviewers in first {len(current_page_reviewers)}")
                
                # Extract reviews from current page (skip duplicates)
                page_review_count = 0
                duplicates_skipped = 0
                
                # Create a set of existing reviewer+title combinations for fast lookup
                existing_reviews = {
                    (r.get('reviewer_name', ''), r.get('title', '')) 
                    for r in self.reviews
                }
                
                print(f"\nDEBUG: Scanning {len(review_elements)} reviews on page {page_num}:")
                for idx, review in enumerate(review_elements, 1):
                    review_data = self._extract_review_data(review)
                    if review_data:
                        # Check if this review already exists (by reviewer name + title)
                        review_signature = (review_data.get('reviewer_name', ''), review_data.get('title', ''))
                        
                        if review_signature not in existing_reviews:
                            self.reviews.append(review_data)
                            existing_reviews.add(review_signature)
                            page_review_count += 1
                            print(f"  [{idx}] ✓ NEW: {review_data.get('reviewer_name', 'N/A')[:30]} - {review_data.get('title', 'N/A')[:40]}")
                        else:
                            duplicates_skipped += 1
                            print(f"  [{idx}] ⊗ DUP: {review_data.get('reviewer_name', 'N/A')[:30]} - {review_data.get('title', 'N/A')[:40]}")
                
                print(f"✓ Extracted {page_review_count} new reviews from page {page_num}", end='')
                if duplicates_skipped > 0:
                    print(f" (skipped {duplicates_skipped} duplicates)", end='')
                print()
                print(f"📊 Total unique reviews collected: {len(self.reviews)}")
                
                # If we got 0 new reviews, we've likely hit a duplicate or end of reviews
                if page_review_count == 0 and page_num > 1:
                    print(f"\n⚠ No new reviews extracted from page {page_num}")
                    print("   → Reached the end or encountering duplicates. Stopping.")
                    break
                
                # Move to next page
                page_num += 1
                
                if page_num <= max_pages:
                    print(f"\n{'='*60}")
                    print(f"🔄 ATTEMPTING TO MOVE TO PAGE {page_num}")
                    print(f"{'='*60}")
                    time.sleep(3)  # Respectful delay between pages
                    
                    # Try to find and use the Next page button
                    next_navigation_success = False
                    
                    print(f"DEBUG: Looking for Next button on current page...")
                    print(f"DEBUG: Current URL before navigation: {driver.current_url}")
                    
                    try:
                        # Find the Next button and get its href
                        next_button = driver.find_element(By.CSS_SELECTOR, "li.a-last a")
                        print(f"DEBUG: ✓ Next button element found")
                        
                        if next_button and next_button.is_displayed():
                            print(f"DEBUG: ✓ Next button is visible")
                            
                            # Get the href attribute (full URL with all parameters)
                            next_href = next_button.get_attribute('href')
                            print(f"DEBUG: Next button href attribute: {next_href}")
                            
                            if next_href:
                                print(f"✓ Next button href: {next_href}")
                                print(f"DEBUG: Clicking Next button (not navigating to URL)...")
                                
                                # Get current URL before clicking
                                old_url = driver.current_url
                                print(f"DEBUG: Current URL before click: {old_url}")
                                
                                # Scroll to button to ensure it's visible
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_button)
                                time.sleep(1)
                                
                                # CLICK the button (Amazon requires actual clicking for session state)
                                try:
                                    # Store first review title before clicking to verify content changes
                                    old_first_review = None
                                    try:
                                        old_review_elem = driver.find_element(By.CSS_SELECTOR, "li[data-hook='review']")
                                        old_first_review_elem = old_review_elem.find_element(By.CSS_SELECTOR, "span[data-hook='review-title'], a[data-hook='review-title']")
                                        old_first_review = old_first_review_elem.text.strip()
                                        print(f"DEBUG: First review before click: '{old_first_review[:50]}'")
                                    except:
                                        pass
                                    
                                    next_button.click()
                                    print(f"DEBUG: ✓ Click executed!")
                                    
                                    # Wait for URL to change
                                    print(f"DEBUG: Waiting for URL to change from {old_url}...")
                                    time.sleep(2)
                                    
                                    # Wait for page to load - check if URL changed and reviews reloaded
                                    for i in range(10):  # Try for up to 10 seconds
                                        new_url = driver.current_url
                                        if new_url != old_url:
                                            print(f"DEBUG: URL changed after {i+1} seconds!")
                                            break
                                        time.sleep(1)
                                    else:
                                        print(f"DEBUG: ⚠ URL did not change after 10 seconds")
                                    
                                    # Wait for reviews to reload
                                    print(f"DEBUG: Waiting for new reviews to load...")
                                    time.sleep(3)
                                    
                                    # Verify content changed by checking first review
                                    new_first_review = None
                                    try:
                                        new_review_elem = driver.find_element(By.CSS_SELECTOR, "li[data-hook='review']")
                                        new_first_review_elem = new_review_elem.find_element(By.CSS_SELECTOR, "span[data-hook='review-title'], a[data-hook='review-title']")
                                        new_first_review = new_first_review_elem.text.strip()
                                        print(f"DEBUG: First review after click: '{new_first_review[:50]}'")
                                    except:
                                        pass
                                    
                                    new_url = driver.current_url
                                    print(f"DEBUG: Final URL: {new_url}")
                                    
                                    # Check if we successfully moved to a new page
                                    url_changed = old_url != new_url
                                    has_page_number = f"pageNumber={page_num}" in new_url or f"pageNumber%3D{page_num}" in new_url
                                    content_changed = old_first_review != new_first_review if (old_first_review and new_first_review) else True
                                    
                                    print(f"DEBUG: URL changed? {url_changed}")
                                    print(f"DEBUG: Has pageNumber={page_num}? {has_page_number}")
                                    print(f"DEBUG: Content changed? {content_changed}")
                                    
                                    if url_changed and (has_page_number or content_changed):
                                        print(f"✓✓✓ SUCCESS! Clicked Next and reached page {page_num}")
                                        print(f"    Full URL: {new_url}")
                                        next_navigation_success = True
                                        already_on_page = True
                                    else:
                                        print(f"⚠⚠⚠ Click did not load new page!")
                                        print(f"    Old URL: {old_url}")
                                        print(f"    New URL: {new_url}")
                                        print(f"    Old content: {old_first_review[:30] if old_first_review else 'N/A'}")
                                        print(f"    New content: {new_first_review[:30] if new_first_review else 'N/A'}")
                                        next_navigation_success = False
                                        already_on_page = False
                                        
                                except Exception as click_error:
                                    print(f"⚠ Click failed: {click_error}")
                                    next_navigation_success = False
                                    already_on_page = False
                            else:
                                print("DEBUG: ⚠ Next button href is None or empty")
                        else:
                            print("DEBUG: ⚠ Next button exists but is not visible")
                            print("⚠ Next button not visible - might be last page")
                            break  # No more pages available
                            
                    except Exception as e:
                        print(f"DEBUG: ❌ Exception while finding Next button: {type(e).__name__}")
                        print(f"DEBUG: Error message: {str(e)}")
                    
                    # If Next button navigation failed, try direct URL construction
                    if not next_navigation_success:
                        print(f"\n{'~'*60}")
                        print(f"→ FALLBACK: Using direct URL construction")
                        fallback_url = f"{self.base_url}&pageNumber={page_num}"
                        print(f"   Fallback URL: {fallback_url}")
                        print(f"{'~'*60}")
                        driver.get(fallback_url)
                        print(f"DEBUG: Fallback navigation completed, waiting 3 seconds...")
                        time.sleep(3)
                        print(f"DEBUG: Current URL after fallback: {driver.current_url}")
                        already_on_page = True  # We just navigated, so set flag
                    else:
                        # Successfully navigated using Next button, continue to next iteration
                        print(f"✓ Navigation successful via Next button, continuing to scrape page {page_num}...")
                        print(f"DEBUG: Setting already_on_page=True for next iteration")
                        continue
                
        except KeyboardInterrupt:
            print("\n\n⚠ Scraping interrupted by user!")
            print(f"💾 Saving {len(self.reviews)} reviews collected so far...")
            try:
                if self.reviews:
                    self.save_to_excel(f"{output_prefix}_interrupted.xlsx")
                    self.save_to_csv(f"{output_prefix}_interrupted.csv")
                    print(f"✓ Saved to {output_prefix}_interrupted.xlsx and .csv")
            except Exception as e:
                print(f"Could not save: {e}")
            driver.quit()
            raise
        
        finally:
            driver.quit()
        
        return self.reviews
    
    def _extract_review_data(self, review_element):
        """
        Extract individual review data from review HTML element
        Based on actual Amazon HTML structure
        """
        try:
            review_data = {}
            
            # Reviewer Name - from a-profile-content > span.a-profile-name
            profile_content = review_element.find('div', class_='a-profile-content')
            if profile_content:
                reviewer_elem = profile_content.find('span', class_='a-profile-name')
                review_data['reviewer_name'] = reviewer_elem.text.strip() if reviewer_elem else "N/A"
            else:
                # Fallback to direct search
                reviewer_elem = review_element.find(['span', 'a'], class_='a-profile-name')
                review_data['reviewer_name'] = reviewer_elem.text.strip() if reviewer_elem else "N/A"
            
            # Star Rating - look for star rating in multiple possible locations
            rating_elem = review_element.find('i', {'data-hook': 'review-star-rating'}) or \
                         review_element.find('i', {'data-hook': 'cmps-review-star-rating'})
            
            if rating_elem:
                # Get the text from the span inside the i element
                rating_span = rating_elem.find('span', class_='a-icon-alt')
                if rating_span:
                    rating_text = rating_span.text.strip()
                    review_data['rating'] = rating_text.split(' ')[0] if rating_text else "N/A"
                else:
                    review_data['rating'] = "N/A"
            else:
                review_data['rating'] = "N/A"
            
            # Review Title - from a-letter-space sibling span
            letter_space = review_element.find('span', class_='a-letter-space')
            if letter_space and letter_space.find_next_sibling('span'):
                title_elem = letter_space.find_next_sibling('span')
                review_data['title'] = title_elem.text.strip() if title_elem else "N/A"
            else:
                # Fallback to data-hook approach
                title_elem = review_element.find(['a', 'span'], {'data-hook': 'review-title'})
                review_data['title'] = title_elem.text.strip() if title_elem else "N/A"
            
            # Review Date
            date_elem = review_element.find('span', {'data-hook': 'review-date'}) or \
                       review_element.find('span', class_='a-size-base a-color-secondary review-date')
            review_data['date'] = date_elem.text.strip() if date_elem else "N/A"
            
            # Review Body - from data-hook="review-collapsed" or "review-body"
            body_elem = review_element.find('div', {'data-hook': 'review-collapsed'}) or \
                       review_element.find('span', {'data-hook': 'review-body'}) or \
                       review_element.find('div', class_='reviewText review-text-content')
            
            if body_elem:
                review_data['review_text'] = body_elem.text.strip()
            else:
                review_data['review_text'] = "N/A"
            
            # Product Features (Color, Configuration, etc.)
            features = review_element.find_all('a', class_='a-size-mini a-link-normal a-color-secondary')
            if not features:
                features = review_element.find_all('a', class_='a-size-mini a-link-normal')
            review_data['product_features'] = ", ".join([f.text.strip() for f in features if f.text.strip()]) if features else "N/A"
            
            # Verified Purchase
            verified = review_element.find('span', {'data-hook': 'avp-badge'}) or \
                      review_element.find('span', class_='a-size-mini a-color-state a-text-bold')
            review_data['verified_purchase'] = "Yes" if verified and "Verified Purchase" in verified.text else "No"
            
            # Helpful Count
            helpful_elem = review_element.find('span', {'data-hook': 'helpful-vote-statement'}) or \
                          review_element.find('span', class_='a-size-base a-color-tertiary cr-vote-text')
            review_data['helpful_count'] = helpful_elem.text.strip() if helpful_elem else "0"
            
            return review_data
        except Exception as e:
            print(f"Error extracting review: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def scrape_reviews_beautifulsoup(self, max_pages=10):
        """
        Alternative method using only BeautifulSoup (faster but requires pre-rendered HTML)
        """
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        page_num = 1
        while page_num <= max_pages:
            url = f"{self.base_url}?pageNumber={page_num}"
            print(f"Scraping page {page_num}...")
            
            response = requests.get(url, headers=headers)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            review_elements = soup.find_all('div', {'data-hook': 'review'})
            
            if not review_elements:
                print(f"No reviews found on page {page_num}. Stopping...")
                break
            
            for review in review_elements:
                review_data = self._extract_review_data(review)
                if review_data:
                    self.reviews.append(review_data)
            
            print(f"Extracted {len(review_elements)} reviews from page {page_num}")
            page_num += 1
            time.sleep(3)  # Be respectful to Amazon servers
        
        return self.reviews
    
    def save_to_csv(self, filename='amazon_reviews.csv'):
        """Save reviews to CSV file"""
        df = pd.DataFrame(self.reviews)
        df.to_csv(filename, index=False, encoding='utf-8')
        print(f"Saved {len(self.reviews)} reviews to {filename}")
    
    def save_to_excel(self, filename='amazon_reviews.xlsx'):
        """Save reviews to Excel file with formatting"""
        if not self.reviews:
            print("No reviews to save")
            return
        
        try:
            import openpyxl
            from openpyxl.styles import Font, Alignment
        except ImportError:
            print("❌ openpyxl not installed. Cannot save to Excel.")
            print("Install with: pip install openpyxl")
            return
        
        df = pd.DataFrame(self.reviews)
        
        # Reorder columns for better readability
        column_order = ['reviewer_name', 'rating', 'title', 'date', 'review_text', 
                       'verified_purchase', 'helpful_count', 'product_features']
        
        # Only include columns that exist
        column_order = [col for col in column_order if col in df.columns]
        df = df[column_order]
        
        # Create Excel writer object
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Reviews', index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Reviews']
            
            # Auto-adjust column widths
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                )
                # Set reasonable limits
                max_length = min(max_length, 100)
                worksheet.column_dimensions[chr(65 + idx)].width = max_length + 2
            
            # Make header row bold
            for cell in worksheet[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Wrap text in review_text column
            if 'review_text' in df.columns:
                review_col_idx = list(df.columns).index('review_text') + 1
                for row in range(2, len(df) + 2):
                    cell = worksheet.cell(row=row, column=review_col_idx)
                    cell.alignment = Alignment(wrap_text=True, vertical='top')
        
        print(f"✓ Saved {len(self.reviews)} reviews to {filename}")
    
    def save_to_json(self, filename='amazon_reviews.json'):
        """Save reviews to JSON file"""
        import json
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.reviews, f, ensure_ascii=False, indent=2)
        print(f"Saved {len(self.reviews)} reviews to {filename}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Scrape Amazon product reviews')
    parser.add_argument('--asin', type=str, default='B09B94RL1R', 
                       help='Amazon ASIN (default: B09B94RL1R for Echo Dot)')
    parser.add_argument('--pages', type=int, default=5,
                       help='Maximum number of pages to scrape (default: 5)')
    parser.add_argument('--output', type=str, default='amazon_reviews',
                       help='Output filename prefix (default: amazon_reviews)')
    parser.add_argument('--from-product', action='store_true',
                       help='Start from product page and click "See all reviews" link')
    args = parser.parse_args()
    
    print(f"Starting review scraping for ASIN: {args.asin}")
    print("This may take a few minutes...\n")
    
    try:
        # Initialize scraper
        scraper = AmazonReviewScraper(asin=args.asin)
        
        # Scrape reviews using Selenium
        print("Starting review scraping with Selenium...")
        print("� Will click 'Next' button to navigate through pages")
        print("🔍 Duplicate page detection enabled\n")
        if args.from_product:
            print("Mode: Starting from product page, will click 'See all reviews'\n")
        reviews = scraper.scrape_reviews_selenium(
            max_pages=args.pages, 
            start_from_product_page=args.from_product,
            save_after_each_page=False,  # Disabled - save only at the end
            output_prefix=args.output
        )
        
        if not reviews:
            print("\nNo reviews were scraped. This could be due to:")
            print("1. Amazon detecting and blocking the scraper")
            print("2. The product having no reviews")
            print("3. The page structure being different than expected")
            print("\nCheck the saved page source files for debugging.")
        else:
            # Save to single Excel file
            print("\n" + "="*50)
            print("💾 Saving all reviews to Excel file...")
            print("="*50)
            
            excel_file = f"{args.output}.xlsx"
            csv_file = f"{args.output}.csv"
            json_file = f"{args.output}.json"
            
            scraper.save_to_excel(excel_file)
            scraper.save_to_csv(csv_file)
            scraper.save_to_json(json_file)
            
            # Print summary
            print("\n" + "="*50)
            print(f"🎉 Successfully scraped {len(reviews)} reviews!")
            print("="*50)
            print(f"\n📊 Excel file: {excel_file}")
            print(f"📄 CSV file: {csv_file}")
            print(f"📋 JSON file: {json_file}")
            print("="*50)
            
            if reviews:
                print("\n📝 Sample review preview:")
                print("-" * 50)
                for key, value in reviews[0].items():
                    display_value = str(value)[:80] + "..." if len(str(value)) > 80 else value
                    print(f"  {key}: {display_value}")
                print("-" * 50)
    
    except Exception as e:
        print(f"\nAn error occurred: {str(e)}")
        print("\nTroubleshooting tips:")
        print("1. Make sure you have the latest ChromeDriver installed")
        print("2. Try running with --pages 1 to test with a single page")
        print("3. Check if you're being shown a CAPTCHA in the browser")
        print("4. The product might not have any reviews")
    
    input("\nPress Enter to exit...")
