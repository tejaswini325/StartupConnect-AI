"""Domain-level email intelligence for a founder's company. It never produces, stores or verifies an
address for a person: it reports what is knowable about the DOMAIN (does it receive mail, which provider)
and lists common pattern TEMPLATES. Turning a template into a person's address would be a guess, and this app
never treats a guess as verified and never sends to one (test sends are locked to the user's own address)."""
from urllib.parse import urlparse

import dns.exception
import dns.resolver

PATTERN_TEMPLATES = ["{first}@domain", "{first}.{last}@domain", "{first}{last}@domain", "{f}{last}@domain", "{first}_{last}@domain", "{last}@domain"]

PROVIDERS = [  # (substring of an MX host, provider)
    ("google.com", "Google Workspace"), ("googlemail.com", "Google Workspace"), ("outlook.com", "Microsoft 365"),
    ("protection.outlook", "Microsoft 365"), ("zoho.", "Zoho Mail"), ("secureserver.net", "GoDaddy"),
    ("mimecast", "Mimecast gateway"), ("pphosted", "Proofpoint gateway"), ("amazonses", "Amazon SES / WorkMail"),
]

NOTES = {
    "mx_found": "The domain accepts email. That says nothing about whether any specific mailbox exists.",
    "no_mx": "The domain publishes no mail servers, so email to it would likely bounce.",
    "no_domain": "This domain doesn't resolve. The website in the record may be wrong.",
    "unavailable": "The DNS lookup couldn't complete (network or timeout). Try again.",
    "no_website": "No website is recorded for this startup, so there is no domain to check.",
}


def domain_of(website: str) -> str:
    host = urlparse(website if "//" in (website or "") else f"https://{website}").netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def _resolve_mx(domain: str) -> list[str]:
    answers = dns.resolver.resolve(domain, "MX", lifetime=4)
    return [str(r.exchange).rstrip(".").lower() for r in sorted(answers, key=lambda r: r.preference)]


def _dns_works() -> bool:
    """Control lookup: a locked-down network can answer NXDOMAIN for every name, which must not be reported as a bad domain."""
    try:
        dns.resolver.resolve("example.com", "A", lifetime=4)
        return True
    except (dns.exception.DNSException, OSError):
        return False


def provider_of(hosts: list[str]) -> str | None:
    for h in hosts:
        for needle, name in PROVIDERS:
            if needle in h:
                return name
    return None


def check_domain(website: str) -> dict:
    domain = domain_of(website or "")
    if not domain:
        return {"domain": "", "status": "no_website", "mx_hosts": [], "provider": None, "note": NOTES["no_website"]}
    try:
        hosts = _resolve_mx(domain)
        status = "mx_found" if hosts else "no_mx"
    except dns.resolver.NXDOMAIN:
        hosts, status = [], ("no_domain" if _dns_works() else "unavailable")
    except dns.resolver.NoAnswer:
        hosts, status = [], ("no_mx" if _dns_works() else "unavailable")
    except (dns.exception.DNSException, OSError):
        hosts, status = [], "unavailable"
    return {"domain": domain, "status": status, "mx_hosts": hosts[:5], "provider": provider_of(hosts), "note": NOTES[status]}
