from __future__ import annotations

import re
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from importlib import import_module
from pathlib import Path

from pypdf import PdfWriter


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_index_gaps import find_gaps
from audit_tbmm_laws import BUNDLE_LAW_NUMBER, plain_html
from build_coverage_batches import route
from build_coverage_queue import queue_publications
from build_index_inventory import build_inventory, fold_title
from independent_coverage_review import count_upper_bound
from match_entry_notices import CORRECTION_SIGNAL, content_words, match_split_title, match_title, page_dates
from screen_coverage_pilot import ENTRY_NOTICE, screen
from triage_coverage_grants import triage


class CoverageInventoryTests(unittest.TestCase):
    def test_coverage_interval_has_positive_upper_bound_for_zero_findings(self) -> None:
        self.assertEqual(count_upper_bound([(100, 10, 0)], 0.05), 29)
        self.assertEqual(count_upper_bound([(100, 10, 0), (20, 20, 4)], 0.025), 40)
        self.assertEqual(count_upper_bound([(10, 5, 5)], 0.025), 10)
        self.assertEqual(count_upper_bound([(10, 10, 3)], 0.025), 3)

    def test_pdf_review_retains_total_when_only_opening_pages_are_read(self) -> None:
        extract = import_module("04_extract")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=100, height=100)
            writer.add_blank_page(width=100, height=100)
            writer.write(path)

            self.assertEqual(extract.pdf_to_pages(path, limit=1), ([""], 2))
            self.assertEqual(extract.pdf_to_pages(path), (["", ""], 2))

    def test_supplement_link_uses_parent_day_when_directory_confirms_year(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "20220915.htm").write_text(
                '<a href="https://www.resmigazete.gov.tr/eskiler/2022/09/20210915M1.htm">issue</a>'
                '<a href="https://www.resmigazete.gov.tr/eskiler/2021/09/20210914M1.htm">earlier</a>',
                encoding="ascii",
            )
            database = root / "index.sqlite"
            build_inventory(root, database)
            self.assertEqual(set(find_gaps(database)), {"20220915M1.htm", "20210914M1.htm"})

    def test_entry_notice_search_handles_calendar_dates_and_corrections(self) -> None:
        notice = fold_title(
            "2018/11380 sayılı Kararın eki listenin 14 üncü sırasında yer alan "
            "“8 Eylül 2018” ibaresi “8 Eylül 2017” şeklinde değiştirilmiştir. "
            "Ek tarihler 3/4/2018 ve 31/02/2018."
        )
        self.assertEqual(page_dates(notice), {"2018-09-08", "2017-09-08", "2018-04-03"})
        self.assertIsNotNone(CORRECTION_SIGNAL.search(notice))

    def test_entry_notice_titles_include_different_official_wording(self) -> None:
        titles = (
            "Bazı Anlaşmaların Yürürlüğe Girdiği Tarihlerin Belirlenmesi Hakkında Karar",
            "Bazı Anlaşmaların Yürürlüğe Girdiği Tarihlerin Tespitine Dair Karar",
            "Bazı Anlaşmaların Yürürlüğe Giriş Tarihlerinin Tespit Edilmesi Hakkında Karar",
            "Bazı Anlaşmaların Yürürlük Tarihlerinin Değiştirilmesi Hakkında Karar",
            "Anlaşma’nın Yürürlük Tarihinin 10 Nisan 2009 Olarak Değiştirilmesi Hakkında Karar",
        )
        for title in titles:
            with self.subTest(title=title):
                self.assertIsNotNone(ENTRY_NOTICE.search(fold_title(title)))
        domestic_title = "Kararnamenin Yürürlük Tarihinden İtibaren Geçerli Olmak Üzere"
        self.assertIsNone(ENTRY_NOTICE.search(fold_title(domestic_title)))

    def test_entry_notice_title_matching_requires_nearby_defence_language(self) -> None:
        aliases = [re.compile(r"\bnijerya\b")]
        title_words = content_words("nijerya askeri egitim is birligi")
        civilian = "nijerya yuksekogretim alaninda egitim is birligi"
        military = "nijerya askeri egitim is birligi anlasmasi"
        self.assertEqual(match_title(civilian, aliases, title_words), (0, ""))
        self.assertEqual(match_title(military, aliases, title_words)[0], len(title_words))

    def test_entry_notice_can_shortlist_ocr_with_split_treaty_title(self) -> None:
        aliases = [re.compile(r"\bnijer\b")]
        words = content_words("nijer askeri alanda egitim teknik bilimsel cerceve anlasmasi")
        page = "askeri alanda egitim cerceve anlasmasi ile nijer teknik bilimsel"
        self.assertEqual(match_split_title(page, aliases, words, content_words(page))[0], len(words))
        nigeria_page = page.replace("nijer", "nijerya")
        self.assertEqual(match_split_title(nigeria_page, aliases, words, content_words(nigeria_page)), (0, ""))

    def test_treaty_heading_and_split_law_number_survive_to_queue(self) -> None:
        index = """
            <p>KANUNLAR</p>
            <p><a href="20170609-2.htm">7023</a>
            <a href="20170609-2.htm">Katar ile uygulama metni</a></p>
            <p>MİLLETLERARASI ANDLAŞMA</p>
            <p><a href="20170609-3.pdf">Genel başlık</a></p>
            <p>YÖNETMELİKLER</p>
            <p><a href="20170609-4.htm">Kurum işlemleri</a></p>
        """
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "20170609.htm").write_bytes(index.encode("windows-1254"))
            database = root / "index.sqlite"
            self.assertEqual(build_inventory(root, database), (1, 4))
            with closing(sqlite3.connect(database)) as conn:
                queue = queue_publications(conn, set())

        prefix = "https://www.resmigazete.gov.tr/eskiler/2017/06/"
        self.assertEqual(set(queue), {prefix + "20170609-2.htm", prefix + "20170609-3.pdf"})
        self.assertEqual(queue[prefix + "20170609-2.htm"]["index_law_no"], "7023")
        self.assertEqual(queue[prefix + "20170609-2.htm"]["title_tr"], "Katar ile uygulama metni")
        self.assertEqual(queue[prefix + "20170609-3.pdf"]["basis"], "treaty_section")

    def test_numbered_laws_inside_bundle_ignore_body_references(self) -> None:
        html = (
            "<u>Kanun\nNo. 6226</u>&nbsp;<u>Kabul Tarihi</u>: 6/4/2011 "
            "5442 sayılı Kanun <u>Kanun No. 6227</u> <u>Kabul Tarihi</u>: 6/4/2011"
        )
        self.assertEqual(BUNDLE_LAW_NUMBER.findall(plain_html(html)), ["6226", "6227"])

    def test_generic_grants_and_entry_date_annexes_are_kept_for_review(self) -> None:
        row = {"source_url": "https://example.org/document",
               "published_release": "False", "known_omission": "False"}
        cases = (
            ("Türkiye Cumhuriyeti ile Arnavutluk Cumhuriyeti Arasında Hibe Anlaşması",
             "unresolved_title"),
            ("Bazı Anlaşmaların Yürürlüğe Girdiği Tarihlerin Tespit Edilmesi Hakkında Karar",
             "entry_into_force"),
            ("Türkiye ve ABD Arasında Denizaltı Karşılıklı Destek Mutabakatı",
             "ambiguous_or_military"),
            ("Türkiye ve Azerbaycan Arasında Personel Mübadelesine İlişkin Protokol",
             "ambiguous_or_military"),
            ("Türkiye ile Özbekistan Arasında Güvenlik Alanında Eğitim ve Öğretime "
             "İlişkin İş Birliği Anlaşması", "ambiguous_or_military"),
            ("Türkiye ile Fransa Arasında İç Güvenlik Alanında İşbirliği Anlaşması",
             "ambiguous_or_military"),
            ("Türkiye Cumhuriyeti Hükümeti İçişleri Bakanlığı ve Pakistan İslam "
             "Cumhuriyeti Hükümeti İçişleri Bakanlığı Arasında Eğitim İşbirliği Anlaşması",
             "ambiguous_or_military"),
            ("Güneydoğu Avrupa Çokuluslu Barış Gücü Anlaşmasına Ek Altıncı Protokol",
             "ambiguous_or_military"),
            ("Türkiye ve Pakistan Arasındaki T-37 Yedek Parçaları ve Teçhizatının "
             "Hibesi Anlaşmasının Yürürlüğe Girmesi Hakkında Karar",
             "ambiguous_or_military"),
        )
        for title, expected_basis in cases:
            with self.subTest(title=title):
                status, basis, _ = screen({**row, "title_tr": title}, {})
                self.assertEqual((status, basis), ("needs_source_review", expected_basis))

    def test_grant_batch_keeps_wrapper_and_overrides_provisional_exclusions(self) -> None:
        title = "Sağlık Alanında Hibe Anlaşmasının Yürürlüğe Girmesi Hakkında Karar"
        expected_signals = ["grant_or_equipment", "entry_into_force_wrapper"]
        self.assertEqual(route(title, "screen_out", "index_title", False, False),
                         ("grant_or_equipment", expected_signals))
        self.assertEqual(route(title, "prior_decision", "v1_review", False, False),
                         ("grant_or_equipment", expected_signals))
        self.assertEqual(route(title, "excluded_civil", "gazette_text", True, False),
                         ("recorded", expected_signals))

    def test_grant_triage_keeps_generic_and_military_health_titles(self) -> None:
        self.assertEqual(triage("Türkiye ile Afganistan Arasındaki Hibe Anlaşması"), ("source_review", ""))
        self.assertEqual(triage("Askerî Sağlık Alanında Hibe Anlaşması"), ("source_review", ""))
        self.assertEqual(triage("Sağlık Alanında Hibe Anlaşması"), ("public_health", "saglik alaninda hibe"))


if __name__ == "__main__":
    unittest.main()
