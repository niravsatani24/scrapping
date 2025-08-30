import asyncio
import os
import json
from playwright.async_api import async_playwright

DOWNLOAD_DIR = "okta_reports"
OUTPUT_JSON = "okta_compliance.json"

async def scrape_okta_trust_center():
    url = "https://security.okta.com/"
    data = {
        "Compliance": [],
        "Reports": [],
        "Self-Assessments": [],
        "Policies": [],
        "Legal": []
    }

    # Ensure download directory exists
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            accept_downloads=True,
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        print(f"Navigating to {url}...")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        
        print("Page loaded, checking page content...")
        
        # Wait for Cloudflare or other protection to pass
        title = await page.title()
        print(f"Initial page title: {title}")
        
        # If we see Cloudflare protection, wait for it to pass
        if "just a moment" in title.lower() or "cloudflare" in title.lower():
            print("Detected Cloudflare protection, waiting for it to pass...")
            # Wait for the title to change or for security-related content to appear
            try:
                await page.wait_for_function(
                    "document.title.toLowerCase().includes('security') || document.title.toLowerCase().includes('okta')",
                    timeout=30000
                )
            except:
                # If that doesn't work, just wait a bit and continue
                await page.wait_for_timeout(5000)
        
        # Check the title again
        title = await page.title()
        print(f"Final page title: {title}")
        
        # Wait for page content to fully load
        try:
            await page.wait_for_selector("text=/compliance/i", timeout=10000)
            print("✅ Page content loaded successfully")
        except:
            print("⚠️  Compliance section not found, continuing with available content...")

        # Extract all content and categorize it properly
        print("\n--- Extracting all available content ---")
        
        # Get all links on the page
        content_links = await page.locator("a[href]").all()
        
        all_items = []
        for link in content_links:
            try:
                href = await link.get_attribute("href")
                text = (await link.inner_text()).strip()
                
                # Skip navigation links and focus on content links
                if (href and text and 
                    not href.startswith("?itemName=") and 
                    not href.startswith("#") and
                    len(text) > 3 and len(text) < 200 and
                    any(keyword in text.lower() for keyword in ['report', 'assessment', 'policy', 'certification', 'audit', 'compliance', 'legal', 'security', 'sox', 'iso', 'soc', 'pci', 'gdpr', 'hipaa', 'fips', 'fedramp'])):
                    
                    # Convert relative URLs to absolute URLs
                    if href.startswith("?"):
                        full_url = f"{url}{href}"
                    elif href.startswith("/"):
                        full_url = f"https://security.okta.com{href}"
                    else:
                        full_url = href
                    
                    item_data = {"name": text, "url": full_url}
                    
                    # Try to download if it's a direct file link
                    if full_url.startswith("http") and any(ext in full_url.lower() for ext in ['.pdf', '.doc', '.docx', '.xlsx', '.csv']):
                        try:
                            async with page.expect_download(timeout=5000) as download_info:
                                await link.click()
                            download = await download_info.value
                            filepath = os.path.join(DOWNLOAD_DIR, download.suggested_filename)
                            await download.save_as(filepath)
                            item_data["local_path"] = filepath
                            print(f"Downloaded: {filepath}")
                        except:
                            print(f"Could not download {full_url}, saving URL only")
                    
                    all_items.append(item_data)
                    
            except Exception as e:
                continue
        
        # Remove duplicates based on URL
        unique_items = []
        seen_urls = set()
        for item in all_items:
            if item["url"] not in seen_urls:
                unique_items.append(item)
                seen_urls.add(item["url"])
        
        # Categorize items based on their names
        for item in unique_items:
            name = item["name"].lower()
            
            # Check if it starts with a category prefix
            if item["name"].startswith("REPORTS\n"):
                item["name"] = item["name"][8:]  # Remove "REPORTS\n" prefix
                data["Reports"].append(item)
            elif item["name"].startswith("SELF-ASSESSMENTS\n"):
                item["name"] = item["name"][18:]  # Remove "SELF-ASSESSMENTS\n" prefix
                data["Self-Assessments"].append(item)
            elif item["name"].startswith("POLICIES\n"):
                item["name"] = item["name"][9:]  # Remove "POLICIES\n" prefix
                data["Policies"].append(item)
            elif item["name"].startswith("LEGAL\n"):
                item["name"] = item["name"][6:]  # Remove "LEGAL\n" prefix
                data["Legal"].append(item)
            # Categorize based on keywords in the name
            elif any(word in name for word in ['soc', 'audit', 'penetration', 'pentest', 'assessment', 'iso', 'pci', 'compliance']):
                if 'policy' in name:
                    data["Policies"].append(item)
                elif any(word in name for word in ['caiq', 'hecvat', 'self-assess']):
                    data["Self-Assessments"].append(item)
                else:
                    data["Reports"].append(item)
            elif any(word in name for word in ['policy', 'acceptable use', 'access control', 'privacy']):
                data["Policies"].append(item)
            elif any(word in name for word in ['legal', 'terms', 'privacy policy']):
                data["Legal"].append(item)
            else:
                # Default to compliance if no clear category
                data["Compliance"].append(item)
        
        print(f"Total unique items found: {len(unique_items)}")
        for section, items in data.items():
            print(f"{section}: {len(items)} items")

        await browser.close()

    return data


if __name__ == "__main__":
    try:
        results = asyncio.run(scrape_okta_trust_center())

        # Save results into JSON file
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        print(f"✅ Scraping complete! Reports saved in '{DOWNLOAD_DIR}' and metadata saved in '{OUTPUT_JSON}'")
        
        # Print summary of what was found
        for section, items in results.items():
            if isinstance(items, list):
                print(f"{section}: {len(items)} items found")
            else:
                print(f"{section}: {items}")
                
    except Exception as e:
        print(f"❌ Scraping failed with error: {e}")
        import traceback
        traceback.print_exc()
