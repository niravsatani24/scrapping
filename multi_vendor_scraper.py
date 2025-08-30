import asyncio
import os
import json
import time
from datetime import datetime
from playwright.async_api import async_playwright
from typing import Dict, List, Any
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DOWNLOAD_DIR = "vendor_compliance_reports"
OUTPUT_JSON = "all_vendors_compliance_v2.json"

# Vendor configurations with their likely compliance/trust page URLs
VENDOR_CONFIGS = {
    "zscaler": {
        "base_url": "https://zscaler.com",
        "trust_urls": [
            "https://www.zscaler.com/compliance/overview"
        ]
    },
    "atlassian": {
        "base_url": "https://atlassian.com",
        "trust_urls": [
            "https://www.atlassian.com/trust/compliance/resources"
        ]
    },
    "slack": {
        "base_url": "https://slack.com",
        "trust_urls": [
            "https://slack.com/intl/en-gb/trust/compliance/gdpr?geocode=en-gb"
        ]
    },
    "zoom": {
        "base_url": "https://zoom.us",
        "trust_urls": [
            "https://www.zoom.com/en/trust/legal-compliance/"
        ]
    },
    "box": {
        "base_url": "https://box.com",
        "trust_urls": [
            "https://www.box.com/en/trust"
        ]
    },
    "dropbox": {
        "base_url": "https://dropbox.com",
        "trust_urls": [
            "https://www.dropbox.com/features/security"
        ]
    },
    "snowflake": {
        "base_url": "https://snowflake.com",
        "trust_urls": [
            "https://trust.snowflake.com/"
        ]
    },
    "databricks": {
        "base_url": "https://databricks.com",
        "trust_urls": [
            "https://www.databricks.com/trust/compliance"
        ]
    },
    "datadog": {
        "base_url": "https://datadoghq.com",
        "trust_urls": [
            "https://www.datadoghq.com/security/?tab=compliance"
        ]
    },
    "mulesoft": {
        "base_url": "https://mulesoft.com",
        "trust_urls": [
            "https://www.mulesoft.com/legal/trust",
            "https://trust.salesforce.com/en/compliance/",
            "https://www.mulesoft.com/legal/security"
        ]
    },
    "segment": {
        "base_url": "https://segment.com",
        "trust_urls": [
            "https://segment.com/security/"
        ]
    },
    "salesforce": {
        "base_url": "https://salesforce.com",
        "trust_urls": [
            "https://trust.salesforce.com/en/compliance/"
        ]
    },
    "servicenow": {
        "base_url": "https://servicenow.com",
        "trust_urls": [
            "https://www.servicenow.com/company/trust/compliance.html"
        ]
    },
    "workday": {
        "base_url": "https://workday.com",
        "trust_urls": [
            "https://www.workday.com/en-us/why-workday/trust/compliance.html"
        ]
    },
    "hubspot": {
        "base_url": "https://hubspot.com",
        "trust_urls": [
            "https://legal.hubspot.com/security?hubs_content=www.hubspot.com/trust&hubs_content-cta=security"
        ]
    },
    "stripe": {
        "base_url": "https://stripe.com",
        "trust_urls": [
            "https://stripe.com/en-de/privacy"
        ]
    },
    "github": {
        "base_url": "https://github.com",
        "trust_urls": [
            "https://github.com/security",
            "https://docs.github.com/en/site-policy",
            "https://github.com/trust"
        ]
    },
    "gitlab": {
        "base_url": "https://about.gitlab.com",
        "trust_urls": [
            "https://about.gitlab.com/security/",
            "https://about.gitlab.com/handbook/legal/",
            "https://about.gitlab.com/privacy/"
        ]
    },
    "twilio": {
        "base_url": "https://twilio.com",
        "trust_urls": [
            "https://www.twilio.com/en-us/trust"
        ]
    },
    "hashicorp": {
        "base_url": "https://hashicorp.com",
        "trust_urls": [
            "https://www.hashicorp.com/en/trust",
            "https://www.hashicorp.com/en/trust/security",
            "https://www.hashicorp.com/en/trust/privacy"
        ]
    },
    "netskope": {
        "base_url": "https://netskope.com",
        "trust_urls": [
            "https://www.netskope.com/security/trust",
            "https://www.netskope.com/company/legal",
            "https://trust.netskope.com"
        ]
    },
    "paloaltonetworks": {
        "base_url": "https://paloaltonetworks.com",
        "trust_urls": [
            "https://www.paloaltonetworks.com/legal-notices",
            "https://www.paloaltonetworks.com/company/legal",
            "https://trust.paloaltonetworks.com"
        ]
    }
}

# Version 2 Vendor configurations with their compliance/trust page URLs
VENDOR_CONFIGS_V2 = {
    "microsoft": {
        "base_url": "https://microsoft.com",
        "trust_urls": [
            "https://www.microsoft.com/en-us/eu-declarations-compliance"
        ]
    },
    "aws": {
        "base_url": "https://aws.amazon.com",
        "trust_urls": [
            "https://aws.amazon.com/financial-services/security-compliance/"
        ]
    },
    "google_cloud": {
        "base_url": "https://cloud.google.com",
        "trust_urls": [
            "https://cloud.google.com/trust-center?hl=en"
        ]
    },
    "ibm": {
        "base_url": "https://ibm.com",
        "trust_urls": [
            "https://www.ibm.com/cloud/compliance"
        ]
    },
    "sap": {
        "base_url": "https://sap.com",
        "trust_urls": [
            "https://www.sap.com/germany/about/trust-center/certification-compliance.html"
        ]
    },
    "oracle": {
        "base_url": "https://oracle.com",
        "trust_urls": [
            "https://www.oracle.com/corporate/security-practices/"
        ]
    },
    "adobe": {
        "base_url": "https://adobe.com",
        "trust_urls": [
            "https://www.adobe.com/trust/compliance/compliance-list.html"
        ]
    },
    "vmware_broadcom": {
        "base_url": "https://broadcom.com",
        "trust_urls": [
            "https://www.broadcom.com/support/trust-center/compliance"
        ]
    },
    "cisco": {
        "base_url": "https://cisco.com",
        "trust_urls": [
            "https://www.cisco.com/c/en/us/about/trust-center.html"
        ]
    },
    "mongodb": {
        "base_url": "https://mongodb.com",
        "trust_urls": [
            "https://www.mongodb.com/products/platform/trust"
        ]
    },
    "splunk": {
        "base_url": "https://splunk.com",
        "trust_urls": [
            "https://about.trustradius.com/"
        ]
    },
    "docusign": {
        "base_url": "https://docusign.com",
        "trust_urls": [
            "https://www.docusign.com/trust/compliance"
        ]
    },
    "zendesk": {
        "base_url": "https://zendesk.com",
        "trust_urls": [
            "https://www.zendesk.de/trust-center/"
        ]
    },
    "hootsuite": {
        "base_url": "https://hootsuite.com",
        "trust_urls": [
            "https://trustcenter.hootsuite.com/"
        ]
    },
    "asana": {
        "base_url": "https://asana.com",
        "trust_urls": [
            "https://asana.com/trust"
        ]
    },
    "smartsheet": {
        "base_url": "https://smartsheet.com",
        "trust_urls": [
            "https://www.smartsheet.com/trust/compliance"
        ]
    },
    "rubrik": {
        "base_url": "https://rubrik.com",
        "trust_urls": [
            "https://www.rubrik.com/compliance-program"
        ]
    },
    "orbus_software": {
        "base_url": "https://orbussoftware.com",
        "trust_urls": [
            "https://www.orbussoftware.com/company"
        ]
    },
    "dynatrace": {
        "base_url": "https://dynatrace.com",
        "trust_urls": [
            "https://www.dynatrace.com/company/trust-center/"
        ]
    },
    "ninjaone": {
        "base_url": "https://ninjaone.com",
        "trust_urls": [
            "https://trustpage.ninjaone.com/"
        ]
    },
    "mendix": {
        "base_url": "https://mendix.com",
        "trust_urls": [
            "https://www.mendix.com/trust/"
        ]
    },
    "ifs_cloud": {
        "base_url": "https://ifs.com",
        "trust_urls": [
            "https://www.ifs.com/about/trust-center"
        ]
    },
    "elastic": {
        "base_url": "https://elastic.co",
        "trust_urls": [
            "https://assurance.elastic.co/"
        ]
    },
    "uipath": {
        "base_url": "https://uipath.com",
        "trust_urls": [
            "https://www.uipath.com/legal/trust-and-security/compliance"
        ]
    },
    "tableau": {
        "base_url": "https://salesforce.com",
        "trust_urls": [
            "https://compliance.salesforce.com/en"
        ]
    },
    "qlik": {
        "base_url": "https://qlik.com",
        "trust_urls": [
            "https://www.qlik.com/us/trust"
        ]
    },
    "cornerstone_ondemand": {
        "base_url": "https://cornerstoneondemand.com",
        "trust_urls": [
            "https://www.cornerstoneondemand.com/"
        ]
    },
    "adp": {
        "base_url": "https://adp.com",
        "trust_urls": [
            "https://www.adp.com/about-adp/data-security.aspx"
        ]
    },
    "sage": {
        "base_url": "https://sage.com",
        "trust_urls": [
            "https://www.sage.com/de-de/vertrauen-sicherheit/#resources"
        ]
    },
    "gainsight": {
        "base_url": "https://gainsight.com",
        "trust_urls": [
            "https://www.gainsight.com/security/"
        ]
    },
    "checkpoint": {
        "base_url": "https://checkpoint.com",
        "trust_urls": [
            "https://www.checkpoint.com/trust-point/"
        ]
    },
    "trend_micro": {
        "base_url": "https://trendmicro.com",
        "trust_urls": [
            "https://www.trendmicro.com/de_de/about/trust-center.html"
        ]
    },
    "sentinelone": {
        "base_url": "https://sentinelone.com",
        "trust_urls": [
            "https://www.sentinelone.com/security-compliance/"
        ]
    },
    "sophos": {
        "base_url": "https://sophos.com",
        "trust_urls": [
            "https://www.sophos.com/en-us/trust/business-certifications"
        ]
    },
    "mcafee_enterprise": {
        "base_url": "https://trellix.com",
        "trust_urls": [
            "https://www.trellix.com/en-gb/about/why-trellix/certifications/"
        ]
    },
    "rapid7": {
        "base_url": "https://rapid7.com",
        "trust_urls": [
            "https://www.rapid7.com/trust/compliance/"
        ]
    },
    "qualys": {
        "base_url": "https://qualys.com",
        "trust_urls": [
            "https://success.qualys.com/support/s/standards"
        ]
    },
    "f5_networks": {
        "base_url": "https://f5.com",
        "trust_urls": [
            "https://www.f5.com/company/trust-center/compliance"
        ]
    },
    "nutanix": {
        "base_url": "https://nutanix.com",
        "trust_urls": [
            "https://www.nutanix.com/trust/compliance-and-certifications"
        ]
    },
    "veeam": {
        "base_url": "https://veeam.com",
        "trust_urls": [
            "https://www.veeam.com/company/trust-center.html?ad=footer"
        ]
    },
    "apigee": {
        "base_url": "https://cloud.google.com",
        "trust_urls": [
            "https://cloud.google.com/compliance?hl=en"
        ]
    },
    "circleci": {
        "base_url": "https://circleci.com",
        "trust_urls": [
            "https://circleci.com/security/"
        ]
    }
}

class VendorComplianceScraper:
    def __init__(self):
        self.download_dir = DOWNLOAD_DIR
        os.makedirs(self.download_dir, exist_ok=True)
        
        # Common compliance keywords to look for (prioritizing certifications)
        self.compliance_keywords = [
            'certification', 'certificate', 'audit', 'soc', 'iso', 'pci', 'hipaa', 
            'fedramp', 'fisma', 'nist', 'csf', 'penetration', 'pentest', 'sox',
            'compliance', 'security', 'privacy', 'gdpr', 'ccpa', 'dora', 'irap', 
            'framework', 'assessment', 'report', 'statement', 'vulnerability',
            'policy', 'agreement', 'dpa', 'baa', 'addendum', 'terms',
            'artificial intelligence', 'ai', 'responsible', 'subprocessor', 'processor',
            'risk', 'governance', 'legal', 'trust', 'transparency'
        ]
        
        # File extensions that might contain certifications
        self.cert_file_extensions = ['.pdf', '.doc', '.docx', '.xlsx', '.csv', '.pem', '.crt', '.p7b']
        
        # Certification-specific keywords for targeted extraction
        self.certification_keywords = [
            'soc 1', 'soc 2', 'soc 3', 'iso 27001', 'iso 27017', 'iso 27018', 
            'iso 9001', 'pci dss', 'hipaa', 'fedramp', 'fisma', 'sox', 'ssae 16',
            'pen test', 'penetration test', 'vulnerability assessment', 'security audit',
            'compliance report', 'attestation', 'certification', 'certificate'
        ]
    
    async def find_working_trust_url(self, page, vendor_name: str, config: Dict) -> str:
        """Try to find a working trust/compliance page for the vendor"""
        working_url = None
        
        logger.info(f"🔍 [{vendor_name.upper()}] Testing {len(config['trust_urls'])} trust URLs...")
        
        for i, url in enumerate(config["trust_urls"], 1):
            try:
                logger.info(f"🌐 [{vendor_name.upper()}] Attempt {i}/{len(config['trust_urls'])}: {url}")
                response = await page.goto(url, wait_until="domcontentloaded", timeout=15000)  # Reduced to 15s
                
                if response and response.status == 200:
                    title = await page.title()
                    logger.info(f"📄 [{vendor_name.upper()}] Page loaded - Title: {title[:100]}...")
                    
                    # Check if page contains compliance-related content
                    body_text = await page.locator("body").inner_text()
                    body_snippet = body_text[:500].replace('\n', ' ').strip()
                    logger.info(f"📝 [{vendor_name.upper()}] Page content preview: {body_snippet}...")
                    
                    compliance_keywords_found = [kw for kw in ['trust', 'compliance', 'security', 'privacy', 'legal', 'certification'] 
                                               if kw in body_text.lower()]
                    
                    if compliance_keywords_found:
                        logger.info(f"✅ [{vendor_name.upper()}] SUCCESS! Found compliance keywords: {compliance_keywords_found}")
                        logger.info(f"🎯 [{vendor_name.upper()}] Using URL: {url}")
                        working_url = url
                        break
                    else:
                        logger.warning(f"⚠️  [{vendor_name.upper()}] Page loaded but no compliance keywords found")
                else:
                    logger.warning(f"❌ [{vendor_name.upper()}] Bad response status: {response.status if response else 'No response'}")
                        
            except Exception as e:
                logger.error(f"💥 [{vendor_name.upper()}] URL failed: {url} - Error: {str(e)[:100]}")
                continue
        
        # If no specific trust URL works, try the main site
        if not working_url:
            try:
                main_url = config["base_url"]
                logger.info(f"🔄 [{vendor_name.upper()}] Trying fallback to main site: {main_url}")
                await page.goto(main_url, wait_until="domcontentloaded", timeout=15000)  # Reduced to 15s
                logger.info(f"🏠 [{vendor_name.upper()}] Using main site as fallback")
                working_url = main_url
            except Exception as e:
                logger.error(f"💀 [{vendor_name.upper()}] Even main site failed: {e}")
        
        return working_url
    
    async def scrape_vendor_compliance(self, vendor_name: str, config: Dict) -> Dict[str, Any]:
        """Scrape compliance documents for a single vendor"""
        logger.info(f"\n🔍 Starting scrape for {vendor_name.upper()}")
        
        data = {
            "vendor": vendor_name,
            "scraped_at": datetime.now().isoformat(),
            "source_url": None,
            "compliance": [],
            "reports": [],
            "certifications": [],
            "policies": [],
            "legal": [],
            "data_processing": [],
            "ai_ethics": [],
            "other": []
        }
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                accept_downloads=True,
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            try:
                page = await context.new_page()
                
                # Find working trust URL
                working_url = await self.find_working_trust_url(page, vendor_name, config)
                if not working_url:
                    logger.error(f"❌ No working URL found for {vendor_name}")
                    return data
                
                data["source_url"] = working_url
                
                # Extract compliance content
                await self.extract_compliance_content(page, data, vendor_name, config["base_url"])
                
                # Try to find and visit additional compliance pages
                await self.explore_additional_pages(page, data, vendor_name, config["base_url"])
                
            except Exception as e:
                logger.error(f"❌ Error scraping {vendor_name}: {e}")
                
            finally:
                await browser.close()
        
        # Categorize and clean up results
        self.categorize_results(data)
        
        total_items = sum(len(items) for key, items in data.items() if isinstance(items, list))
        logger.info(f"✅ {vendor_name}: Found {total_items} compliance items")
        
        return data
    
    async def extract_compliance_content(self, page, data: Dict, vendor_name: str, base_url: str):
        """Extract compliance-related content from the current page with focus on certifications"""
        try:
            current_url = page.url
            logger.info(f"🔍 [{vendor_name.upper()}] Extracting content from: {current_url}")
            
            # Get all links on the page
            content_links = await page.locator("a[href]").all()
            logger.info(f"🔗 [{vendor_name.upper()}] Found {len(content_links)} total links on page")
            
            certification_items = []
            compliance_items = []
            file_downloads = []
            
            for i, link in enumerate(content_links):
                try:
                    href = await link.get_attribute("href")
                    text = (await link.inner_text()).strip()
                    
                    if not href or not text or len(text) < 3 or len(text) > 300:
                        continue
                    
                    # Skip internal page anchors and javascript links
                    if href.startswith("#") or href.startswith("javascript:"):
                        continue
                    
                    text_lower = text.lower()
                    href_lower = href.lower()
                    
                    # Check for certification-specific keywords first
                    cert_keywords_found = [kw for kw in self.certification_keywords if kw in text_lower]
                    compliance_keywords_found = [kw for kw in self.compliance_keywords if kw in text_lower or kw in href_lower]
                    
                    if cert_keywords_found or compliance_keywords_found:
                        # Convert relative URLs to absolute URLs
                        if href.startswith("/"):
                            full_url = f"{base_url}{href}"
                        elif href.startswith("?"):
                            full_url = f"{current_url}{href}"
                        elif not href.startswith("http"):
                            full_url = f"{base_url}/{href}"
                        else:
                            full_url = href
                        
                        item_data = {
                            "name": text.replace("\n", " ").strip(),
                            "url": full_url,
                            "keywords_found": cert_keywords_found + compliance_keywords_found,
                            "is_certification": bool(cert_keywords_found),
                            "source_page": current_url
                        }
                        
                        # Check if it's a downloadable file
                        is_file = any(ext in full_url.lower() for ext in self.cert_file_extensions)
                        
                        if is_file:
                            logger.info(f"📄 [{vendor_name.upper()}] Found potential cert file: {text[:50]}... -> {full_url}")
                            try:
                                # Quick download attempt with short timeout
                                async with page.expect_download(timeout=3000) as download_info:  # 3 seconds max
                                    await link.click()
                                download = await download_info.value
                                safe_filename = f"{vendor_name}_{download.suggested_filename}".replace(" ", "_")
                                filepath = os.path.join(self.download_dir, safe_filename)
                                await download.save_as(filepath)
                                item_data["local_path"] = filepath
                                file_downloads.append(filepath)
                                logger.info(f"✅ [{vendor_name.upper()}] Downloaded: {safe_filename}")
                            except Exception as e:
                                logger.info(f"⚡ [{vendor_name.upper()}] Download timeout/failed for {text[:30]}... - continuing")
                        
                        if cert_keywords_found:
                            certification_items.append(item_data)
                            logger.info(f"🏆 [{vendor_name.upper()}] CERTIFICATION found: {text[:60]}... (keywords: {cert_keywords_found})")
                        else:
                            compliance_items.append(item_data)
                            logger.info(f"📋 [{vendor_name.upper()}] Compliance item: {text[:60]}... (keywords: {compliance_keywords_found})")
                        
                except Exception as e:
                    continue
            
            # Add items to data with detailed logging
            if certification_items:
                data["other"].extend(certification_items)
                logger.info(f"🎯 [{vendor_name.upper()}] Added {len(certification_items)} certification items")
            
            if compliance_items:
                data["other"].extend(compliance_items)
                logger.info(f"📊 [{vendor_name.upper()}] Added {len(compliance_items)} compliance items")
            
            if file_downloads:
                logger.info(f"💾 [{vendor_name.upper()}] Successfully downloaded {len(file_downloads)} files")
            
            total_found = len(certification_items) + len(compliance_items)
            logger.info(f"📈 [{vendor_name.upper()}] Page extraction complete: {total_found} relevant items found")
            
        except Exception as e:
            logger.error(f"💥 [{vendor_name.upper()}] Error extracting content: {str(e)[:100]}")
    
    async def explore_additional_pages(self, page, data: Dict, vendor_name: str, base_url: str):
        """Explore additional compliance-related pages with detailed logging"""
        try:
            logger.info(f"🌐 [{vendor_name.upper()}] Starting exploration of additional compliance pages...")
            
            # Look for common compliance page patterns (prioritize certification-related)
            compliance_patterns = [
                "certification", "certificates", "audit", "soc", "iso", "compliance", 
                "security", "trust", "legal", "privacy", "governance", "transparency"
            ]
            
            visited_urls = set()
            pages_explored = 0
            max_pages = 5  # Limit to avoid infinite crawling
            
            for pattern in compliance_patterns:
                if pages_explored >= max_pages:
                    logger.info(f"🛑 [{vendor_name.upper()}] Reached maximum page limit ({max_pages})")
                    break
                    
                try:
                    logger.info(f"🔍 [{vendor_name.upper()}] Looking for links with pattern: '{pattern}'")
                    pattern_links = await page.locator(f"a[href*='{pattern}']").all()
                    logger.info(f"🔗 [{vendor_name.upper()}] Found {len(pattern_links)} links matching '{pattern}'")
                    
                    for i, link in enumerate(pattern_links[:2]):  # Limit to 2 links per pattern
                        if pages_explored >= max_pages:
                            break
                            
                        try:
                            href = await link.get_attribute("href")
                            link_text = (await link.inner_text()).strip()
                            
                            if href and href not in visited_urls:
                                if href.startswith("/"):
                                    full_url = f"{base_url}{href}"
                                elif not href.startswith("http"):
                                    full_url = f"{base_url}/{href}"
                                else:
                                    full_url = href
                                
                                visited_urls.add(href)
                                pages_explored += 1
                                
                                logger.info(f"🚀 [{vendor_name.upper()}] Exploring page {pages_explored}: {link_text[:50]}...")
                                logger.info(f"🌐 [{vendor_name.upper()}] URL: {full_url}")
                                
                                original_url = page.url
                                await page.goto(full_url, wait_until="domcontentloaded", timeout=10000)  # Reduced to 10s
                                await page.wait_for_timeout(1000)  # Reduced wait time
                                
                                # Extract content from this page
                                items_before = sum(len(items) for items in data.values() if isinstance(items, list))
                                await self.extract_compliance_content(page, data, vendor_name, base_url)
                                items_after = sum(len(items) for items in data.values() if isinstance(items, list))
                                items_found = items_after - items_before
                                
                                logger.info(f"📊 [{vendor_name.upper()}] Page {pages_explored} yielded {items_found} new items")
                                
                                # Go back to original page for next exploration
                                await page.goto(original_url, wait_until="domcontentloaded", timeout=10000)  # Reduced to 10s
                                
                        except Exception as e:
                            logger.warning(f"⚠️  [{vendor_name.upper()}] Failed to explore link: {str(e)[:50]}")
                            continue
                            
                except Exception as e:
                    logger.warning(f"⚠️  [{vendor_name.upper()}] Pattern '{pattern}' search failed: {str(e)[:50]}")
                    continue
            
            logger.info(f"🏁 [{vendor_name.upper()}] Exploration complete: visited {pages_explored} additional pages")
                    
        except Exception as e:
            logger.error(f"💥 [{vendor_name.upper()}] Error exploring additional pages: {str(e)[:100]}")
    
    def categorize_results(self, data: Dict):
        """Categorize the extracted items into appropriate categories with certification priority"""
        items_to_categorize = data.pop("other", [])
        
        vendor_name = data.get("vendor", "unknown")
        logger.info(f"📂 [{vendor_name.upper()}] Categorizing {len(items_to_categorize)} items...")
        
        certification_count = 0
        
        for item in items_to_categorize:
            name = item["name"].lower()
            url = item["url"].lower()
            
            # Check if it was marked as certification during extraction
            is_certification = item.get("is_certification", False)
            keywords_found = item.get("keywords_found", [])
            has_file = "local_path" in item
            
            # Prioritize certifications (especially if file was downloaded)
            if (is_certification or 
                any(word in name for word in ['soc 1', 'soc 2', 'soc 3', 'iso 27001', 'iso 27017', 'iso 27018', 'pci dss', 'hipaa', 'fedramp']) or
                any(word in name for word in ['certificate', 'certification', 'audit report', 'compliance report', 'attestation']) or
                has_file):
                data["certifications"].append(item)
                certification_count += 1
                logger.info(f"🏆 [{vendor_name.upper()}] CERT: {name[:60]}... {'(FILE)' if has_file else '(LINK)'}")
                
            elif any(word in name for word in ['artificial intelligence', 'ai', 'responsible ai', 'machine learning']):
                data["ai_ethics"].append(item)
                
            elif any(word in name for word in ['dpa', 'data processing agreement', 'processor', 'subprocessor', 'data processing']):
                data["data_processing"].append(item)
                
            elif any(word in name for word in ['report', 'statement', 'transparency report', 'security report', 'annual report']):
                data["reports"].append(item)
                
            elif any(word in name for word in ['policy', 'procedure', 'terms', 'agreement', 'addendum', 'privacy policy', 'acceptable use']):
                data["policies"].append(item)
                
            elif any(word in name for word in ['legal', 'regulatory', 'law', 'notice', 'disclaimer']):
                data["legal"].append(item)
                
            else:
                # Default to compliance if no clear category
                data["compliance"].append(item)
        
        logger.info(f"🎯 [{vendor_name.upper()}] Categorization complete:")
        for category, items in data.items():
            if isinstance(items, list) and items:
                downloaded_files = sum(1 for item in items if "local_path" in item)
                logger.info(f"   📋 {category}: {len(items)} items ({downloaded_files} files)")
        
        logger.info(f"🏆 [{vendor_name.upper()}] Found {certification_count} certification items!")
    
    async def scrape_all_vendors(self, process_version1=True, process_version2=True) -> Dict[str, Any]:
        """Scrape compliance documents from all vendors (both version 1 and 2)"""
        logger.info("🚀 Starting multi-vendor compliance scraping...")
        
        # Combine both version 1 and version 2 vendors
        all_vendor_configs = {}
        
        if process_version1:
            all_vendor_configs.update(VENDOR_CONFIGS)
            logger.info(f"📦 Added {len(VENDOR_CONFIGS)} Version 1 vendors")
        
        if process_version2:
            all_vendor_configs.update(VENDOR_CONFIGS_V2)
            logger.info(f"📦 Added {len(VENDOR_CONFIGS_V2)} Version 2 vendors")
        
        all_results = {
            "scraped_at": datetime.now().isoformat(),
            "total_vendors": len(all_vendor_configs),
            "version1_vendors": len(VENDOR_CONFIGS) if process_version1 else 0,
            "version2_vendors": len(VENDOR_CONFIGS_V2) if process_version2 else 0,
            "vendors": {}
        }
        
        # Process ALL vendors sequentially to avoid overwhelming servers
        # For initial testing, let's start with a few vendors to ensure everything works
        test_run = False  # Set to False to process all vendors
        
        if test_run:
            # Test with a mix of version 1 and version 2 vendors
            test_vendors = ["zscaler", "slack", "stripe", "microsoft", "aws", "google_cloud"]
            vendors_to_process = {k: v for k, v in all_vendor_configs.items() if k in test_vendors}
            logger.info(f"🧪 TEST MODE: Processing {len(test_vendors)} vendors for testing")
        else:
            vendors_to_process = all_vendor_configs
            logger.info(f"🚀 FULL MODE: Processing all {len(all_vendor_configs)} vendors")
        
        for vendor_name, config in vendors_to_process.items():
            try:
                # Determine if this is a version 1 or version 2 vendor
                vendor_version = "v1" if vendor_name in VENDOR_CONFIGS else "v2"
                logger.info(f"🏷️  Processing {vendor_name} ({vendor_version})")
                
                vendor_data = await self.scrape_vendor_compliance(vendor_name, config)
                vendor_data["version"] = vendor_version  # Add version info to the data
                all_results["vendors"][vendor_name] = vendor_data
                
                # Add a small delay between vendors
                await asyncio.sleep(1)  # Reduced delay
                
            except Exception as e:
                logger.error(f"❌ Failed to scrape {vendor_name}: {e}")
                all_results["vendors"][vendor_name] = {
                    "vendor": vendor_name,
                    "version": "v1" if vendor_name in VENDOR_CONFIGS else "v2",
                    "error": str(e),
                    "scraped_at": datetime.now().isoformat()
                }
        
        return all_results

async def main():
    scraper = VendorComplianceScraper()
    
    try:
        # Only process version 2 companies (set process_version1=False)
        results = await scraper.scrape_all_vendors(process_version1=False, process_version2=True)
        
        # Save results to JSON file
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Scraping complete! Results saved to '{OUTPUT_JSON}'")
        
        # Print summary
        print("\n" + "="*80)
        print("📊 SCRAPING SUMMARY")
        print("="*80)
        
        total_items = 0
        successful_vendors = 0
        v1_successful = 0
        v2_successful = 0
        v1_total_items = 0
        v2_total_items = 0
        
        for vendor_name, vendor_data in results["vendors"].items():
            if "error" not in vendor_data:
                successful_vendors += 1
                vendor_total = sum(len(items) for key, items in vendor_data.items() if isinstance(items, list))
                total_items += vendor_total
                
                vendor_version = vendor_data.get("version", "unknown")
                if vendor_version == "v1":
                    v1_successful += 1
                    v1_total_items += vendor_total
                elif vendor_version == "v2":
                    v2_successful += 1
                    v2_total_items += vendor_total
                
                print(f"✅ {vendor_name.upper()} ({vendor_version}): {vendor_total} compliance items")
            else:
                vendor_version = vendor_data.get("version", "unknown")
                print(f"❌ {vendor_name.upper()} ({vendor_version}): Failed - {vendor_data['error'][:50]}...")
        
        print("="*80)
        print(f"🎯 Successfully scraped {successful_vendors}/{results['total_vendors']} vendors")
        print(f"   📦 Version 1: {v1_successful}/{results['version1_vendors']} vendors ({v1_total_items} items)")
        print(f"   📦 Version 2: {v2_successful}/{results['version2_vendors']} vendors ({v2_total_items} items)")
        print(f"📋 Total compliance items found: {total_items}")
        print(f"📁 Reports saved in: {DOWNLOAD_DIR}")
        print(f"📄 Metadata saved in: {OUTPUT_JSON}")
        print("="*80)
        
    except Exception as e:
        logger.error(f"❌ Scraping failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
