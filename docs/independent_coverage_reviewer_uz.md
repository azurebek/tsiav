# Nashrlarni mustaqil tekshirish

`review.csv` faylidagi 120 nashrning har biri bo‘yicha asl Resmî Gazete manbasini oching. `official_annex_urls` ustunida asl nashrga bevosita bog‘langan PDF ilovalar berilgan. Qonun faqat tasdiqlashni ma’qullasa va bitim mazmuni ochiq qolsa, qonun raqami bo‘yicha tegishli qaror, bitim matni yoki parlament dosyesini qidiring. Ko‘rik davomida `review_id` va `source_url` qiymatlarini saqlang.

Avvalgi tasnif, audit xulosalari va ishchi dataset bilan solishtirishni `review.csv` to‘ldirilgandan keyinga qoldiring. Qarorni nashrning o‘z matni, tegishli moddasi yoki ilovasiga tayab yozing. Bitta nashrda bir necha mustaqil hujjat berilgan bo‘lsa, har birini ko‘ring.

| Ustun | Savol |
| --- | --- |
| `core` | Nashrda Turkiya va bitta hamkor o‘rtasida aniq mudofaa yoki harbiy hamkorlik majburiyati, vazifasi yoki tartibini belgilaydigan bitim bormi? |
| `extended_only` | Nashrda politsiya, jandarmariya, qirg‘oq qo‘riqlash yoki boshqa fuqaroviy huquqni muhofaza qilish idoralari uchun aniq ikki tomonlama hamkorlikni belgilaydigan bitim bormi? |

Har ikki ustunga `yes`, `no` yoki `unclear` kiriting. Bitimning qamrovini bir marta belgilang. Bitta nashrda har ikki qamrovga tegishli alohida bitimlar bo‘lsa, ikkala ustunda ham `yes` ishlatiladi. `yes` uchun tegishli bitimni `reason` ustunida nomlang. `unclear` uchun qanday manba yoki band yetishmayotganini yozing. Ko‘rib chiqilmagan katak bo‘sh qolsin.

Qamrovga Turkiya ichki qonuni, ko‘p tomonlama bitim, NATO idorasi hujjati, parlamentning joylashtirishga ruxsati, faqat bojxona yoki fuqaroviy himoyaga oid bitim, umumiy hamkorlik deklaratsiyasi kirmaydi. Keng mavzuli bitimning alohida moddasi yoki tarkibiy ilovasida aniq majburiyat bo‘lsa, shu bandni `evidence_locator` ustunida ko‘rsating. Tuzatish protokolida aynan o‘zgargan moddalarga qarang.

Har bir javob uchun `evidence_url` ustuniga tekshirilgan rasmiy URL, `evidence_locator` ustuniga sahifa, modda yoki hujjat raqami va `reason` ustuniga qisqa asos kiriting. Manbani ochib bo‘lmasa, urinish manzilini, foydalanishdagi muammoni va `unclear` javobini qayd eting. Bir javobga ikkita manba kerak bo‘lsa, asosiy manzilni `evidence_url` ga, ikkinchisini `reason` ga qo‘shing.

To‘ldirilgan faylni UTF-8 formatidagi CSV sifatida saqlang. Tahlil birligi gazeta nashri. Bitta bitimning qonuni va ijroiya qarori ikki nashr bo‘lishi mumkin.
