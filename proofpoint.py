import asyncio
import os
import json
from playwright.async_api import async_playwright

DOWNLOAD_DIR = "proofpoint_reports"
OUTPUT_JSON = "proofpoint_compliance.json"

async def scrape_proofpoint_trust_center():
    base_url = "https://www.proofpoint.com"
    url = "https://www.proofpoint.com/us/legal/trust"
    data = {
        "Compliance": [],
        "Reports": [],
        "Certifications": [],
        "Policies": [],
        "Legal": [],
        "Data_Processing": [],
        "AI_Ethics": []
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
        
        title = await page.title()
        print(f"Page title: {title}")
        
        # Wait for page content to fully load
        try:
            await page.wait_for_selector("h1, h2, .trust", timeout=10000)
            print("✅ Page content loaded successfully")
        except:
            print("⚠️  Trust content not found, continuing with available content...")

        # Extract all content and categorize it properly
        print("\n--- Extracting all available content ---")
        
        # Look for main sections and links on the trust page
        content_links = await page.locator("a[href]").all()
        
        all_items = []
        for link in content_links:
            try:
                href = await link.get_attribute("href")
                text = (await link.inner_text()).strip()
                
                # Filter for compliance-related content
                if (href and text and 
                    len(text) > 3 and len(text) < 200 and
                    any(keyword in text.lower() for keyword in [
                        'compliance', 'certification', 'audit', 'security', 'privacy', 'gdpr', 'ccpa',
                        'soc', 'iso', 'nist', 'dora', 'irap', 'policy', 'agreement', 'dpa', 'baa',
                        'framework', 'assessment', 'report', 'statement', 'addendum', 'terms',
                        'artificial intelligence', 'ai', 'responsible', 'subprocessor', 'processor'
                    ])):
                    
                    # Convert relative URLs to absolute URLs
                    if href.startswith("/"):
                        full_url = f"{base_url}{href}"
                    elif href.startswith("?"):
                        full_url = f"{url}{href}"
                    elif not href.startswith("http"):
                        full_url = f"{base_url}/{href}"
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
        
        # Look for specific compliance documents and links on the trust page
        print("\n--- Looking for specific compliance sections and documents ---")
        
        # Check for cards or sections with compliance content
        cards = await page.locator(".card, [class*='card'], article, section").all()
        for card in cards:
            try:
                card_text = await card.inner_text()
                if any(keyword in card_text.lower() for keyword in ['alignment', 'nist', 'dora', 'irap', 'certification', 'compliance', 'framework']):
                    # Look for links within this card
                    card_links = await card.locator("a[href]").all()
                    for link in card_links:
                        try:
                            href = await link.get_attribute("href")
                            text = (await link.inner_text()).strip()
                            if href and text:
                                if href.startswith("/"):
                                    full_url = f"{base_url}{href}"
                                elif not href.startswith("http"):
                                    full_url = f"{base_url}/{href}"
                                else:
                                    full_url = href
                                
                                item_data = {"name": text, "url": full_url, "type": "compliance_document"}
                                all_items.append(item_data)
                                print(f"Found compliance document: {text} -> {full_url}")
                        except:
                            continue
            except:
                continue
        
        # Look for specific compliance keywords in headings and links
        compliance_keywords = [
            "NIST Cybersecurity Framework", "NIS2", "DORA", "IRAP", "SOC", "ISO", 
            "Data Processing Agreement", "Business Associate Agreement", "GDPR",
            "CCPA", "Privacy Shield", "Standard Contractual Clauses", "DPA",
            "Subprocessors", "Technical and Organizational Measures", "TOMS",
            "Security Certification", "Compliance Report", "Audit Report"
        ]
        
        for keyword in compliance_keywords:
            try:
                # Look for text containing these keywords
                elements = await page.locator(f"text*=\"{keyword}\"").all()
                for element in elements:
                    try:
                        # Check if it's a link or find parent link
                        if await element.evaluate("el => el.tagName") == "A":
                            href = await element.get_attribute("href")
                            text = (await element.inner_text()).strip()
                        else:
                            parent_link = element.locator("xpath=ancestor-or-self::a[@href]").first
                            if await parent_link.count() > 0:
                                href = await parent_link.get_attribute("href")
                                text = (await parent_link.inner_text()).strip()
                            else:
                                continue
                        
                        if href and text:
                            if href.startswith("/"):
                                full_url = f"{base_url}{href}"
                            elif not href.startswith("http"):
                                full_url = f"{base_url}/{href}"
                            else:
                                full_url = href
                            
                            item_data = {"name": text, "url": full_url, "keyword": keyword}
                            all_items.append(item_data)
                            print(f"Found {keyword} related: {text} -> {full_url}")
                    except:
                        continue
            except:
                continue
        
        # Add known compliance document URLs from the trust center
        known_compliance_urls = [
            "/us/legal/trust/alignment-with-nist-cybersecurity-framework-and-nis2",
            "/us/legal/trust/dora-faqs", 
            "/us/legal/trust/irap-email-protection",
            "/us/legal/trust/artificial-intelligence",
            "/us/legal/trust/data-processing-agreement",
            "/us/legal/trust/data-processing-and-retention",
            "/us/legal/trust/subprocessors-by-location",
            "/us/legal/trust/data-privacy-and-security-information-sheets",
            "/us/legal/trust/policies-and-procedures-toms-and-product-certifications",
            "/us/legal/trust/contracts",
            "/us/legal/trust/legal-and-regulatory-landscape",
            "/us/legal/trust/proof-of-concept-poc-and-faqs"
        ]
        
        print("\n--- Adding known compliance document URLs ---")
        for path in known_compliance_urls:
            full_url = f"{base_url}{path}"
            # Extract title from path
            title = path.split("/")[-1].replace("-", " ").title()
            item_data = {"name": title, "url": full_url, "type": "known_compliance_doc"}
            all_items.append(item_data)
            print(f"Added known doc: {title} -> {full_url}")
        
        # Navigate to sub-pages if they exist
        print("\n--- Exploring sub-pages for additional content ---")
        sub_pages = []
        
        # Look for potential sub-pages
        for item in all_items:
            if any(keyword in item["name"].lower() for keyword in ["certification", "policy", "agreement", "privacy"]):
                sub_pages.append(item["url"])
        
        # Visit a few key sub-pages to extract more content
        for sub_url in sub_pages[:5]:  # Limit to first 5 to avoid too many requests
            try:
                print(f"Visiting sub-page: {sub_url}")
                await page.goto(sub_url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(2000)  # Wait for content to load
                
                # Extract links from sub-page
                sub_links = await page.locator("a[href]").all()
                for link in sub_links:
                    try:
                        href = await link.get_attribute("href")
                        text = (await link.inner_text()).strip()
                        
                        if (href and text and 
                            len(text) > 3 and len(text) < 200 and
                            any(keyword in text.lower() for keyword in [
                                'download', 'pdf', 'certificate', 'report', 'audit', 'compliance',
                                'soc', 'iso', 'certification', 'assessment', 'security'
                            ])):
                            
                            if href.startswith("/"):
                                full_url = f"{base_url}{href}"
                            elif not href.startswith("http"):
                                full_url = f"{base_url}/{href}"
                            else:
                                full_url = href
                            
                            item_data = {"name": text, "url": full_url, "source_page": sub_url}
                            
                            # Try to download if it's a direct file link
                            if full_url.endswith('.pdf') or '.pdf' in full_url:
                                try:
                                    async with page.expect_download(timeout=5000) as download_info:
                                        await link.click()
                                    download = await download_info.value
                                    filepath = os.path.join(DOWNLOAD_DIR, download.suggested_filename)
                                    await download.save_as(filepath)
                                    item_data["local_path"] = filepath
                                    print(f"Downloaded from sub-page: {filepath}")
                                except:
                                    print(f"Could not download {full_url}, saving URL only")
                            
                            all_items.append(item_data)
                            
                    except:
                        continue
                        
            except Exception as e:
                print(f"Error visiting sub-page {sub_url}: {e}")
                continue
        
        # Remove duplicates based on URL
        unique_items = []
        seen_urls = set()
        for item in all_items:
            if item["url"] not in seen_urls:
                unique_items.append(item)
                seen_urls.add(item["url"])
        
        # Categorize items based on their names and content
        for item in unique_items:
            name = item["name"].lower()
            
            # Categorize based on keywords in the name
            if any(word in name for word in ['artificial intelligence', 'ai', 'responsible ai']):
                data["AI_Ethics"].append(item)
            elif any(word in name for word in ['dpa', 'data processing agreement', 'processor', 'subprocessor']):
                data["Data_Processing"].append(item)
            elif any(word in name for word in ['soc', 'iso', 'audit', 'assessment', 'penetration', 'certification']):
                data["Certifications"].append(item)
            elif any(word in name for word in ['report', 'statement', 'compliance report']):
                data["Reports"].append(item)
            elif any(word in name for word in ['policy', 'procedure', 'terms', 'agreement', 'addendum']):
                data["Policies"].append(item)
            elif any(word in name for word in ['legal', 'regulatory', 'law', 'privacy policy']):
                data["Legal"].append(item)
            else:
                # Default to compliance if no clear category
                data["Compliance"].append(item)
        
        print(f"\nTotal unique items found: {len(unique_items)}")
        for section, items in data.items():
            print(f"{section}: {len(items)} items")

        await browser.close()

    return data


if __name__ == "__main__":
    try:
        results = asyncio.run(scrape_proofpoint_trust_center())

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
