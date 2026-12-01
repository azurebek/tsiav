"""Record a conservative first-pass scope decision for each pilot publication."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from build_index_inventory import ROOT, fold_title


PILOT_YEARS = {"2017", "2025"}
ENTRY_NOTICE = re.compile(
    r"\b(?:yururluk|yururluge (?:girdigi|giris)) tarih(?:ler)?in(?:in|e)?\b"
    r".*\b(?:tespit\w*|belirlenmesi|degistirilmesi)\b"
)
MILITARY_OR_AMBIGUOUS = re.compile(
    r"asker|\bsavunma\b|kuvvet|tatbikat|silah|harp|ordu\b|genelkurmay|gizlilik dereceli|denizalti|"
    r"istihbarat|jandarma|kolluk|sahil guvenlik|stratejik ortaklik|genel is ?birligi|"
    r"guvenlik is ?birligi|guvenlik alaninda (?:is ?birligi|egitim|ogretim)|"
    r"\bpolis\b|kent guvenlik yonetim sistemi|cokuluslu baris gucu|"
    r"icisleri bakanligi.{0,140}egitim is ?birligi|"
    r"uygun gorulen alanlar|denizcilik anlasmasi|"
    r"yedek parca|techizat|\bpersonel(?:in)? mubadelesi"
)
DOMESTIC_TITLE = re.compile(
    r"yonetmelik|yonetmeligi|teblig|\batama\b|atanmasi|vekalet etme|kanunlarda degisiklik|"
    r"kanun hukmunde kararname|kamulastiril|kadro ihdas|yillik program|kanununun degis"
)
INTERNATIONAL_FORM = re.compile(
    r"arasinda(?:ki)? |milletlerarasi|anlasmanin onaylanmasi|andlasmanin onaylanmasi"
)
CIVIL_TOPIC = re.compile(
    r"tarim|hayvancilik|veteriner|bitki koruma|ormancilik|orman yanginlari|balikcilik|"
    r"serbest ticaret|tercihli ticaret|ekonomik (?:is ?birligi|ortaklik)|yatirimlarin karsilikli|"
    r"cifte vergilendir|vergi kacakciligi|gumruk|gocmen|goc alanin|vize|geri kabul|"
    r"kara ?yolu|kara ulastir|hava ulastir|demir ?yolu|surucu belge|deniz biyolojik|"
    r"kultur|genclik ve spor|spor alanin|saglik ve tip|sosyal guvenlik|istihdam|"
    r"dogal gaz|enerji alanin|meteoroloji|su alanin|altyapi|insaat|"
    r"hukumlu|adli is ?birligi|adalet akademisi|finansal istihbara|"
    r"insani yardim|petrol boru|turizm|deprem|diplomatik temsilcilik|kalkinma bankasi|"
    r"standardi[sz]asyon|urun guvenligi|ticarette teknik engel|avrupa komisyonu|"
    r"demiryol|deniz ulastir|deniz tasimacil|sivil havacilik|deniz trafik|balikcil|deniz memeli|"
    r"yuksekogretim|mesleki egitim|ogrenim belgesi|okullarinin kurulusu|ortak film|"
    r"spor alan|spor faaliyet|nufus isleri|vatandaslarin karsilikli seyahat|"
    r"konsolosluk|diplomatik misyon|cocuk haklar|cocuk kacirma|"
    r"vergi konular|adli yardimlasma|suclularin iadesi|uyusturucu ve psikotrop|"
    r"elektrik alanin|hidrokarbon|madenler alanin|madencilik|insaat|sehircilik|"
    r"gaz nakil koridoru|su temini|cevre alan|iklim degisikligi|ekonomik komisyon|"
    r"ekonomik, (?:ticari|ticaret)|ticari, ekonomik|ekonomik ve teknik|"
    r"tibbi urun|tibbi ekipman|ilac analizi|hastane yonetim|saglik alanin|"
    r"gemilerin ihtiyati haczi|gemi ipotek|zeytinyagi|kahve anlasma|rotterdam sozlesme|"
    r"gemi adamlarinin egitim|gemiadamlarinin egitim|denizcilik calisma|"
    r"yapi malzemeleri|isgucunun gelistirilmesi|standartlar ve metroloji|"
    r"katilim oncesi yardim|eylem programina ait|aksiyon programina ait"
)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def screen(row: dict[str, str], prior: dict[str, dict[str, str]]) -> tuple[str, str, str]:
    url = row["source_url"]
    title = fold_title(row["title_tr"])
    if row["published_release"] == "True":
        return "tracked_release", "release_link", "Already linked to a released instrument."
    if row["known_omission"] == "True":
        return "confirmed_missing", "audit_control", "Source for a verified instrument absent from the release."
    if not title:
        return "needs_source_review", "missing_title", "Read publication because the index has no title."
    if ENTRY_NOTICE.search(title):
        return "needs_source_review", "entry_into_force", "Review decision and annex for each referenced instrument."
    if url in prior:
        return "prior_decision", "v1_review", prior[url]["review_reason"]
    if DOMESTIC_TITLE.search(title) and not INTERNATIONAL_FORM.search(title):
        return "screen_out", "index_title", "Domestic legislation or administrative action named in title."
    if MILITARY_OR_AMBIGUOUS.search(title):
        return "needs_source_review", "ambiguous_or_military", "Check the parties, obligations and approval text."
    topic = re.split(r" arasinda(?:ki)? ", title)[-1]
    match = CIVIL_TOPIC.search(topic) or CIVIL_TOPIC.search(title)
    if match:
        return "screen_out", "index_title", f"Civil subject named in title: {match[0]}."
    return "needs_source_review", "unresolved_title", "Read source or record an explicit title review."


def publication_decision(
    row: dict[str, str],
    prior: dict[str, dict[str, str]],
    manual: dict[str, dict[str, str]],
) -> tuple[str, str, str, str]:
    decision = manual.get(row["source_url"])
    if decision is not None:
        return decision["disposition"], decision["basis"], decision["reason"], decision["evidence_locator"]
    disposition, basis, reason = screen(row, prior)
    return disposition, basis, reason, ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, default=ROOT / "tmp/coverage/publication_queue_expanded.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "tmp/coverage/pilot_publication_review.csv")
    parser.add_argument("--decisions", type=Path, default=ROOT / "data/audit/pilot_publication_decisions.csv")
    args = parser.parse_args()
    prior = {row["source_url"]: row for row in read_csv(ROOT / "data/interim/review_full.csv")}
    manual = {row["source_url"]: row for row in read_csv(args.decisions)} if args.decisions.is_file() else {}
    rows = [row for row in read_csv(args.queue) if row["rg_date"][:4] in PILOT_YEARS]
    if manual.keys() - {row["source_url"] for row in rows}:
        raise ValueError("Pilot decisions contain URLs absent from the pilot queue.")
    counts: Counter[tuple[str, str]] = Counter()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rg_date", "source_url", "title_tr", "disposition", "basis", "reason", "evidence_locator"])
        for row in rows:
            status, basis, reason, locator = publication_decision(row, prior, manual)
            counts[row["rg_date"][:4], status] += 1
            writer.writerow([row["rg_date"], row["source_url"], row["title_tr"], status, basis, reason, locator])
    for (year, status), count in sorted(counts.items()):
        print(f"{year} {status}: {count}")


if __name__ == "__main__":
    main()
