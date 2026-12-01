# TSİAV v1.1.0 uchun 120 nashrning mustaqil ko‘rigi

**2026-yil 1-dekabr.** Avval sarlavhasi bo‘yicha chiqarilgan 2 710 ta nashrdan tanlangan 120 tasi tekshirildi. Tanlamada asosiy jadvalga yoki faqat kengaytirilgan jadvalga kiritish mezoniga javob beradigan nashr aniqlanmadi. Ko‘rik asosida ishchi nomzodga tuzatish kiritish talab etilmadi. Unda 183 ta asosiy, kengaytirilgan jadvalda esa jami 265 ta bitim bor.

## Usul va natija

Oldindan muzlatilgan tanlama to‘rt davr va uch nashr turi kesishmasidan tuzilgan. Har guruhdan 10 tadan nashr tekshirildi. Uchta AI agentga 40 tadan nashr berildi. Har bir nashr bo‘yicha bitta agent qaror chiqardi. Agentlar avvalgi tasniflar va bir-birining javoblarini ko‘rmasdan rasmiy nashrlar, ilovalar va kerak bo‘lganda parlament dosyelarini o‘qidi. Skanerlangan sahifalarni o‘qishda OCR ishlatildi. Koordinator 120 ID va URLni muzlatilgan tanlamaga solishtirdi, dalil maydonlari to‘ldirilganini tekshirdi va ayrim chegaraviy qarorlarni manba matniga qaytib ko‘rdi.

| Ko‘rsatkich | Asosiy qamrov | Faqat kengaytirilgan qamrov |
|---|---:|---:|
| Mezonlarga javob bergan nashr | 0 / 120 | 0 / 120 |
| Noaniq yoki javobsiz nashr | 0 | 0 |
| Guruh hajmi bo‘yicha vaznlangan ulush | 0,00% | 0,00% |
| 2 710 nashr ichidagi ulush uchun konservativ 95% oraliq | 0–7,08% | 0–7,08% |

Har bir mezon uchun alohida hisoblangan oraliq 0 dan 192 tagacha **nashr**ga mos keladi. Bu baho sarlavha bo‘yicha chiqarilgan nashrlar ro‘yxatiga tegishli. Bir bitim bir nechta nashrda uchrashi, bitta nashr esa bir necha bitimni tasdiqlashi mumkin. Hisoblash tanlama dizaynidagi noaniqlikni ifodalaydi. Har bir nashrga bitta agent baho bergani sababli kodlovchilar o‘rtasidagi kelishuv va tasnif xatosi alohida o‘lchanmagan.

## Chegaraviy qarorlar

- **R037, yoqilg‘i kontrabandasi.** Ilovaning 23–24-bandlarida mashg‘ulot bojxona hamkorligiga kiritilgan. Mas’ullar savdo, moliya, iqtisodiyot va energetika idoralari. Kodlash qo‘llanmasida faqat bojxonaga tegishli bitimlar asosiy hamda kengaytirilgan jadvallardan tashqarida turadi. [4476-son qaror, PDF 8-bet](https://www.resmigazete.gov.tr/eskiler/2021/09/20210907-1.pdf#page=8)
- **R052, jinoiy ishlar bo‘yicha yordam.** Bitimning 2-moddasida markaziy aloqa organlari ko‘rsatilgan. 38-modda INTERPOLni vaqtinchalik hibs so‘rovini uzatish yo‘llaridan biri sifatida belgilaydi. Agent ikki mamlakat politsiyasi zimmasiga yuklangan alohida hamkorlik vazifasini aniqlamagan. [2011/1949-son qaror ilovasi, PDF 13-bet](https://www.resmigazete.gov.tr/eskiler/2011/07/20110705M1-8-1.pdf#page=13)
- **R117, aviatsiya xavfsizligi.** Ruanda bilan bitimning 14-moddasida samolyotni olib qochish holatida tomonlar ko‘rsatadigan yordam va maslahatlashuv belgilangan. Ijro tartibi hukumatlar va aviatsiya ishtirokchilariga tegishli. Shu asosda ikkala qamrov savoliga ham salbiy javob berilgan. [TBMM dosyesi, 24–26-betlar](https://cdn.tbmm.gov.tr/KKBSPublicFile/D26/Y1/T1/DosyaKomisyonRaporunuVerdi/b473fa87-d923-4cc7-8c2e-37af7c1f6268.pdf#page=24)

## Tekshiruvni takrorlash

Qatorlar bo‘yicha javoblar `data/audit/independent_coverage_responses.csv` faylida. Unda asl nashr manzili, har ikkala qaror, dalil manzili, modda yoki sahifa va qaror asosi bor. Guruhlar bo‘yicha hajmlar hamda ishonch oralig‘ini loyiha ildizidan quyidagi buyruq bilan qayta hisoblash mumkin.

```bash
python scripts/independent_coverage_review.py --responses data/audit/independent_coverage_responses.csv
```
