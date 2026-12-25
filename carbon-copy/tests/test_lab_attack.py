"""Round twenty-nine: funds under pressure from an outside investor. Made-up papers and prices, results worked out by hand."""
from engine import lab_attack as K

OLD = """<SEC-HEADER>
SUBJECT COMPANY:
	COMPANY DATA:
		COMPANY CONFORMED NAME:			SOME EQUITY FUND INC
FILED BY:
	COMPANY DATA:
		COMPANY CONFORMED NAME:			LOUD PARTNERS LP
</SEC-HEADER>
<DOCUMENT><TYPE>SC 13D<TEXT>
SECURITIES AND EXCHANGE COMMISSION  SCHEDULE 13D  SOME EQUITY FUND INC (Name of Issuer)
Common Stock, par value $.01
(Title of Class of Securities) 123456789 (CUSIP Number)</TEXT></DOCUMENT>"""
NEW = OLD.replace("Common Stock, par value $.01\n(Title of Class of Securities)", "<securitiesClassTitle>Common Shares of Beneficial Interest</securitiesClassTitle>")


class Client:
    """Two pages of papers for each fund, the way the SEC gives them."""
    def __init__(self, funds):
        self.funds = funds

    def get(self, url, raw=False):
        if raw:
            return (NEW if "-26-" in url else OLD).encode()
        rows = self.funds.get(url.split("CIK")[1][:10], [])
        part = rows[1:] if "submissions-001" in url else rows[:1]
        page = {k: [r[i] for r in part] for i, k in enumerate(("filingDate", "acceptanceDateTime", "form", "accessionNumber"))}
        return page if "submissions-001" in url else dict(filings=dict(recent=page, files=[dict(name=url.split("/")[-1].replace(".json", "-submissions-001.json"))]))


def test_the_cover_of_a_paper():
    assert K.cover(OLD)[:2] == (["LOUD PARTNERS LP"], ["SOME EQUITY FUND INC"]) and K.cover(OLD)[2].endswith("Common Stock, par value $.01")
    assert K.cover(NEW)[2] == "Common Shares of Beneficial Interest"
    assert K.cover("nothing of use")[2] == "?"


def test_the_list_of_papers(monkeypatch, tmp_path):
    (tmp_path / "f.csv").write_text("symbol,cik,name\nAAA,11,A\nAAB,11,A\nBBB,12,B\n")
    monkeypatch.setattr(K.lab_funds, "LIST", tmp_path / "f.csv")
    rows = [("2026-03-02", "2026-03-02T16:05:00.000Z", "SCHEDULE 13D", "0000000001-26-000001"), ("2009-05-01", "2009-05-01T12:00:00.000Z", "SC 13D", "0000000001-09-000001"),
            ("2010-05-01", "2010-05-01T12:00:00.000Z", "SC 13D/A", "0000000001-10-000001"), ("2010-06-01", "2010-06-01T12:00:00.000Z", "SC 13G", "0000000001-10-000002")]
    said = []
    K.papers(Client({"0000000011": rows}), lambda *a, sep=" ": said.append(sep.join(map(str, a))))
    assert said[0] == "FUND|11|AAA/AAB|2009-05-01|2026-03-02|2|1|2010-05-01" and said[-1] == "FUND|12|BBB|-|-|0|0|"
    assert said[1].startswith("HIT|11|AAA/AAB|2009-05-01|2009-05-01T12:00:00.000Z|SC 13D|0000000001-09-000001|LOUD PARTNERS LP|SOME EQUITY FUND INC|") and len(said) == 4 and said[2].endswith("Common Shares of Beneficial Interest")
