#!/usr/bin/env python3
"""
Universal Full-JD Extractor for ats-resume-tailor (Windows, macOS, Linux).
Supports:
  - Greenhouse Public Boards API (boards.greenhouse.io / job-boards.greenhouse.io / ?gh_jid=...)
  - Lever Postings API (jobs.lever.co)
  - Ashby Posting API (jobs.ashbyhq.com)
  - Workday CXS JSON API (*.myworkdayjobs.com)
  - Oracle Cloud HCM REST API (*.oraclecloud.com, including ShortDescriptionStr)
  - Eightfold AI API (*.eightfold.ai)
  - Amazon.jobs Global JSON API (amazon.jobs across US, UK, EU, APAC, India)
  - Apple Careers (__staticRouterHydrationData)
  - Google Careers (normalizing /u/<n>/ account switcher URLs)
  - Schema.org JobPosting (application/ld+json) & Next.js (__NEXT_DATA__)
  - Clean SSR HTML extraction + automatic cross-platform headless Chromium (--dump-dom) fallback
"""

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

from browser_utils import dump_dom

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    s = re.sub(r"(?is)<(script|style|noscript|svg|path)[^>]*>.*?</\1>", " ", raw)
    s = re.sub(r"(?i)<(br|p|div|li|tr|h[1-6]|section|article)[^>]*>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def extract_ld_jobposting(raw_html: str) -> dict:
    for m in re.finditer(r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', raw_html):
        try:
            data = json.loads(m.group(1).strip())
        except Exception:
            continue
        candidates = (
            data
            if isinstance(data, list)
            else ([data] + (data.get("@graph", []) if isinstance(data, dict) else []))
        )
        for item in candidates:
            if isinstance(item, dict) and "JobPosting" in str(item.get("@type", "")):
                loc = ""
                jl = item.get("jobLocation")
                if isinstance(jl, list) and jl:
                    jl = jl[0]
                if isinstance(jl, dict):
                    addr = jl.get("address", {})
                    if isinstance(addr, dict):
                        loc = ", ".join(
                            str(addr.get(k, "")).strip()
                            for k in ("addressLocality", "addressRegion", "addressCountry")
                            if addr.get(k)
                        )
                org = item.get("hiringOrganization", {})
                comp = org.get("name", "") if isinstance(org, dict) else ""
                desc = strip_html(
                    "\n".join(
                        str(item.get(k) or "")
                        for k in (
                            "description",
                            "responsibilities",
                            "qualifications",
                            "skills",
                            "experienceRequirements",
                        )
                    )
                )
                return {
                    "company": comp,
                    "title": item.get("title", ""),
                    "location": loc,
                    "postedDate": str(item.get("datePosted", ""))[:10],
                    "jdText": desc,
                    "method": "json-ld",
                }
    return {}


def fetch_greenhouse(url: str) -> dict:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    m = re.search(r"greenhouse\.io/([^/]+)/jobs/(\d+)", url)
    board, jid = (m.group(1), m.group(2)) if m else ("", "")
    if not jid and "gh_jid" in qs:
        jid = qs["gh_jid"][0]
        board = parsed.netloc.replace("www.", "").split(".")[0]
    if not (board and jid):
        return {}
    api_url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}"
    r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
    if r.status_code == 200:
        j = r.json()
        return {
            "url": url,
            "status": 200,
            "active": True,
            "company": j.get("company_name") or board.capitalize(),
            "title": j.get("title", ""),
            "location": (j.get("location") or {}).get("name", ""),
            "postedDate": str(j.get("updated_at", ""))[:10],
            "jdText": strip_html(html.unescape(j.get("content", ""))),
            "method": "greenhouse-api",
        }
    return {}


def fetch_lever(url: str) -> dict:
    m = re.search(r"jobs\.lever\.co/([^/]+)/([0-9a-fA-F-]{20,})", url)
    if not m:
        return {}
    site, jid = m.group(1), m.group(2)
    api_url = f"https://api.lever.co/v0/postings/{site}/{jid}"
    r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
    if r.status_code == 200:
        j = r.json()
        lists_txt = "\n\n".join(
            f"{lst.get('text', '')}\n{strip_html(lst.get('content', ''))}"
            for lst in (j.get("lists") or [])
        )
        jd = "\n\n".join(
            part
            for part in (
                strip_html(j.get("description", "")),
                lists_txt,
                strip_html(j.get("additional", "")),
            )
            if part
        )
        return {
            "url": url,
            "status": 200,
            "active": True,
            "company": site.capitalize(),
            "title": j.get("text", ""),
            "location": (j.get("categories") or {}).get("location", ""),
            "postedDate": "",
            "jdText": jd,
            "method": "lever-api",
        }
    return {}


def fetch_ashby(url: str) -> dict:
    m = re.search(r"jobs\.ashbyhq\.com/([^/]+)/([0-9a-fA-F-]{20,})", url)
    if not m:
        return {}
    board, jid = m.group(1), m.group(2)
    api_url = f"https://api.ashbyhq.com/posting-api/job-board/{board}"
    r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
    if r.status_code == 200:
        for job in r.json().get("jobs", []):
            if str(job.get("id")) == jid or jid in str(job.get("jobUrl", "")):
                return {
                    "url": url,
                    "status": 200,
                    "active": True,
                    "company": board.capitalize(),
                    "title": job.get("title", ""),
                    "location": job.get("location", ""),
                    "postedDate": str(job.get("publishedAt", ""))[:10],
                    "jdText": strip_html(job.get("descriptionHtml") or job.get("descriptionPlain") or ""),
                    "method": "ashby-api",
                }
    return {}


def fetch_workday(url: str) -> dict:
    parsed = urlparse(url)
    host = f"{parsed.scheme}://{parsed.netloc}"
    tenant = parsed.netloc.split(".")[0]
    parts = [p for p in parsed.path.split("/") if p]
    if parts and re.match(r"^[a-z]{2}(-[A-Z]{2})?$", parts[0]):
        parts = parts[1:]
    if "job" in parts:
        j_idx = parts.index("job")
        site = parts[j_idx - 1] if j_idx > 0 else parts[0]
        job_path = "/".join(parts[j_idx + 1 :])
        api_url = f"{host}/wday/cxs/{tenant}/{site}/job/{job_path}"
        r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
        if r.status_code == 200:
            j = r.json().get("jobPostingInfo", {})
            return {
                "url": url,
                "status": 200,
                "active": bool(j.get("title")),
                "company": tenant.capitalize(),
                "title": j.get("title", ""),
                "location": j.get("location", "")
                + (f" ({j.get('additionalLocations')})" if j.get("additionalLocations") else ""),
                "postedDate": j.get("startDate", ""),
                "jdText": strip_html(j.get("jobDescription", "")),
                "method": "workday-cxs-api",
            }
    return {}


def fetch_oracle_hcm(url: str) -> dict:
    parsed = urlparse(url)
    host = f"{parsed.scheme}://{parsed.netloc}"
    m = re.search(r"/job/(\d+)", parsed.path)
    if not m:
        return {}
    rid = m.group(1)
    api_url = (
        f"{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails"
        f"?expand=all&onlyData=true&finder=ById;Id=%22{rid}%22"
    )
    r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
    if r.status_code == 200 and r.json().get("items"):
        it = r.json()["items"][0]
        jd = strip_html(
            "\n\n".join(
                str(it.get(k) or "")
                for k in (
                    "ShortDescriptionStr",
                    "ExternalDescriptionStr",
                    "ExternalResponsibilitiesStr",
                    "ExternalQualificationsStr",
                    "CorporateDescriptionStr",
                )
                if it.get(k)
            )
        )
        return {
            "url": url,
            "status": 200,
            "active": True,
            "company": it.get("OrganizationName") or parsed.netloc.split(".")[0],
            "title": it.get("Title", ""),
            "location": it.get("PrimaryLocation", ""),
            "postedDate": str(it.get("ExternalPostedStartDate", ""))[:10],
            "jdText": jd,
            "method": "oracle-hcm-api",
        }
    return {"url": url, "status": r.status_code, "active": False, "jdText": "", "method": "oracle-hcm-api-empty"}


def fetch_eightfold(url: str) -> dict:
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    host = f"{parsed.scheme}://{parsed.netloc}"
    netloc_parts = parsed.netloc.replace("www.", "").split(".")
    tenant = netloc_parts[1] if netloc_parts[0] == "careers" and len(netloc_parts) >= 2 else netloc_parts[0]
    m = re.search(r"/job/(\d+)", parsed.path)
    if not m:
        return {}
    jid = m.group(1)
    explicit_domain = qs.get("domain", [""])[0]
    candidates = [d for d in (explicit_domain, f"{tenant}.com", "") if d is not None]
    seen_d = set()
    for domain in candidates:
        if domain in seen_d:
            continue
        seen_d.add(domain)
        q = f"?domain={domain}" if domain else ""
        api_url = f"{host}/api/apply/v2/jobs/{jid}{q}"
        r = requests.get(api_url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
        if r.status_code == 200:
            try:
                j = r.json()
            except Exception:
                continue
            if j.get("name") or j.get("job_description"):
                locs = j.get("locations") or [j.get("location", "")]
                meta_lines = [
                    f"{lbl}: {j.get(fld)}"
                    for lbl, fld in (
                        ("Department", "department"),
                        ("Business Unit", "business_unit"),
                        ("Requisition ID", "display_job_id"),
                    )
                    if j.get(fld)
                ]
                meta_prefix = ("\n".join(meta_lines) + "\n\n") if meta_lines else ""
                return {
                    "url": url,
                    "status": 200,
                    "active": True,
                    "company": tenant.capitalize(),
                    "title": j.get("name", ""),
                    "location": ", ".join(str(x) for x in locs if x),
                    "postedDate": str(j.get("t_create", "")),
                    "jdText": meta_prefix + strip_html(j.get("job_description", "")),
                    "method": "eightfold-api",
                }
    return {}


def fetch_amazon(url: str) -> dict:
    m = re.search(r"/jobs/(\d+)", url)
    if not m:
        return {}
    jid = m.group(1)
    r = requests.get(
        f"https://www.amazon.jobs/en/search.json?offset=0&result_limit=10&base_query={jid}",
        headers={**HEADERS, "Accept": "application/json"},
        timeout=15,
    )
    if r.status_code == 200:
        for j in r.json().get("jobs", []):
            if str(j.get("id_icims")) == jid or str(j.get("id")) == jid or jid in str(j.get("job_path", "")):
                jd = strip_html(
                    "\n\n".join(
                        str(j.get(k) or "")
                        for k in ("description", "basic_qualifications", "preferred_qualifications")
                        if j.get(k)
                    )
                )
                return {
                    "url": url,
                    "status": 200,
                    "active": True,
                    "company": "Amazon",
                    "title": j.get("title", ""),
                    "location": j.get("normalized_location") or j.get("location", ""),
                    "postedDate": j.get("posted_date", ""),
                    "jdText": jd,
                    "method": "amazon-search-json",
                }
    return {}


def fetch_apple(url: str, raw_html: str) -> dict:
    m = re.search(r'window\.__staticRouterHydrationData\s*=\s*JSON\.parse\("(.+?)"\);\s*</script>', raw_html, re.S)
    if not m:
        return {}
    try:
        unescaped = json.loads(f'"{m.group(1)}"')
        hyd = json.loads(unescaped)
        jd_obj = hyd.get("loaderData", {}).get("jobDetails", {}).get("jobsData", {})
        if jd_obj:
            locs = [loc.get("name", "") for loc in jd_obj.get("locations", []) if loc.get("name")]
            jd = "\n\n".join(
                f"{k}:\n{strip_html(str(jd_obj.get(k) or ''))}"
                for k in (
                    "jobSummary",
                    "description",
                    "minimumQualifications",
                    "keyQualifications",
                    "preferredQualifications",
                    "educationAndExperience",
                )
                if jd_obj.get(k)
            )
            return {
                "url": url,
                "status": 200,
                "active": True,
                "company": "Apple",
                "title": jd_obj.get("postingTitle", ""),
                "location": ", ".join(locs),
                "postedDate": str(jd_obj.get("postingDateMeta", "")),
                "jdText": jd,
                "method": "apple-hydration",
            }
    except Exception:
        pass
    return {}


def fetch_one(url: str) -> dict:
    try:
        fetch_url = re.sub(r"(google\.com/about/careers/applications)/u/\d+(/jobs/)", r"\1\2", url)
        if "eightfold.ai" in fetch_url or re.search(r"/careers/job/\d+", fetch_url):
            res = fetch_eightfold(fetch_url)
            if res and res.get("jdText"):
                return res

        for matcher, handler in (
            ("greenhouse.io", fetch_greenhouse),
            ("gh_jid=", fetch_greenhouse),
            ("jobs.lever.co", fetch_lever),
            ("jobs.ashbyhq.com", fetch_ashby),
            ("myworkdayjobs.com", fetch_workday),
            ("oraclecloud.com", fetch_oracle_hcm),
            ("amazon.jobs", fetch_amazon),
        ):
            if matcher in fetch_url:
                res = handler(fetch_url)
                if res and res.get("jdText"):
                    return res

        r = requests.get(fetch_url, headers=HEADERS, timeout=20, allow_redirects=True)
        raw_html = r.text or ""

        if "jobs.apple.com" in fetch_url:
            res = fetch_apple(url, raw_html)
            if res and res.get("jdText"):
                return res

        ld = extract_ld_jobposting(raw_html)
        if ld and len(ld.get("jdText", "")) >= 350:
            return {"url": url, "finalUrl": r.url, "status": r.status_code, "active": True, **ld}

        body_text = strip_html(raw_html)
        method = "ssr-html"
        if "google.com/about/careers" in fetch_url and "Minimum qualifications:" in body_text:
            pos = max(0, body_text.find("Minimum qualifications:") - 450)
            body_text = body_text[pos:]

        if len(body_text) < 500 or "enable javascript" in body_text.lower():
            dom = dump_dom(fetch_url)
            if dom:
                ld_dom = extract_ld_jobposting(dom)
                if ld_dom and len(ld_dom.get("jdText", "")) >= 350:
                    return {
                        "url": url,
                        "finalUrl": r.url,
                        "status": r.status_code,
                        "active": True,
                        **ld_dom,
                        "method": "chromium-json-ld",
                    }
                dom_text = strip_html(dom)
                if len(dom_text) > len(body_text):
                    body_text = dom_text
                    method = "chromium-dom"

        title_m = re.search(r"(?is)<title[^>]*>(.*?)</title>", raw_html)
        page_title = strip_html(title_m.group(1)) if title_m else ""
        return {
            "url": url,
            "finalUrl": r.url,
            "status": r.status_code,
            "active": r.status_code == 200 and len(body_text) >= 250,
            "company": urlparse(fetch_url).netloc,
            "title": (ld or {}).get("title") or page_title,
            "location": (ld or {}).get("location", ""),
            "postedDate": (ld or {}).get("postedDate", ""),
            "jdText": body_text[:25000],
            "method": method,
        }
    except Exception as exc:
        return {"url": url, "status": 0, "active": False, "error": str(exc), "jdText": "", "method": "error"}


def main():
    parser = argparse.ArgumentParser(description="Extract full untruncated JDs from job posting URLs")
    parser.add_argument("urls", nargs="+", help="Job posting URLs to fetch")
    parser.add_argument("--out", required=True, help="Output JSON path")
    args = parser.parse_args()

    seen = set()
    results = []
    for u in args.urls:
        norm = u.strip() if ("jobid=" in u.lower() or "gh_jid=" in u.lower()) else u.split("?")[0].rstrip("/")
        if norm in seen:
            continue
        seen.add(norm)
        res = fetch_one(u)
        results.append(res)
        print(
            f"[{res.get('status')}] {res.get('method')} | active={res.get('active')} | "
            f"len={len(res.get('jdText', ''))} | {res.get('company')} — {str(res.get('title', ''))[:65]}"
        )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {len(results)} extracted JDs -> {out_path}")


if __name__ == "__main__":
    main()
