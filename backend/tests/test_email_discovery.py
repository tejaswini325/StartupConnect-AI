from app.services import email_discovery as ed


def fid(client, name):
    return client.get("/api/founders", params={"q": name}).json()["items"][0]["id"]


def test_domain_parsing_and_provider_detection():
    assert ed.domain_of("https://www.razorpay.com/path") == "razorpay.com" and ed.domain_of("hasura.io") == "hasura.io" and ed.domain_of("") == ""
    assert ed.provider_of(["aspmx.l.google.com", "alt1.aspmx.l.google.com"]) == "Google Workspace"
    assert ed.provider_of(["x-com.mail.protection.outlook.com"]) == "Microsoft 365" and ed.provider_of(["mail.unknown.example"]) is None


def test_endpoint_reports_domain_facts_only(client, monkeypatch):
    monkeypatch.setattr(ed, "_resolve_mx", lambda d: ["aspmx.l.google.com"])
    j = client.get(f"/api/founders/{fid(client, 'Harshil')}/email-discovery").json()
    assert j["domain"] == "razorpay.com" and j["status"] == "mx_found" and j["provider"] == "Google Workspace" and j["website_verified"] is True
    assert j["public_email"] is None and all("{" in p and "@domain" in p for p in j["pattern_templates"])
    assert "Harshil" not in str(j) and any("never sends" in c for c in j["caveats"])


def test_failures_are_reported_not_hidden(client, monkeypatch):
    import dns.resolver

    def boom(d):
        raise dns.resolver.NXDOMAIN()
    monkeypatch.setattr(ed, "_resolve_mx", boom)
    monkeypatch.setattr(ed, "_dns_works", lambda: True)
    assert client.get(f"/api/founders/{fid(client, 'Ritesh')}/email-discovery").json()["status"] == "no_domain"
    monkeypatch.setattr(ed, "_dns_works", lambda: False)  # broken resolver: don't blame the domain
    assert client.get(f"/api/founders/{fid(client, 'Ritesh')}/email-discovery").json()["status"] == "unavailable"
    monkeypatch.setattr(ed, "_resolve_mx", lambda d: (_ for _ in ()).throw(OSError("offline")))
    assert client.get(f"/api/founders/{fid(client, 'Ritesh')}/email-discovery").json()["status"] == "unavailable"
    j = client.get(f"/api/founders/{fid(client, 'Kushagra')}/email-discovery").json()  # no website recorded
    assert j["status"] == "no_website" and j["domain"] == ""
    assert client.get("/api/founders/99999/email-discovery").status_code == 404
