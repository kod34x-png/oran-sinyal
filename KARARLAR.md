# KARARLAR

Her satır: tarih — karar — gerekçe (sayılarla) — doğrulama ölçütü. Kural değişikliği için bir grupta en az 30 sonuçlanmış kayıt şart; haftada en fazla 3 kural değişikliği.

## Geçmiş (özet, git geçmişinden)
- 2026-11-06 — Sıkı kurallar: Pinnacle şartı (≥%8) + iddaa ≥%4, en az 3 ölçüm/6 saat, geri dönen düşüş elenir.
- 2026-11-29 — 2.80 ve üstü gizli (gölge), sitede yalnız güçlü+, haber/onay gücü düşürmez, 60/45/5 dk kilitler, İY kaldırıldı. Gerekçe: eski kurallarda 2.80+ n=19, tutma %5, ROI −%82; <2.80 n=53, ROI +%13.
- 2026-11-30 — Asya (Singbet/SBOBet) onayı maç sonuna taşındı: OddsPapi ücretsiz planı yalnız bitmiş maç geçmişi veriyor.

## 2026-12-01 (haftalık çalışma #1)
- Durum — 29 Kasım kurallarından sonra gösterilen (lock=60, shadow=false) sonuçlanmış sinyal: 4 (2 tuttu, %50; beklenen %46; ROI +%2; CLV ort. +%4,6, 3/4 pozitif). Kilitler (tüm kayıt, gölge dahil): 60 dk n=9 ROI +%43; 45 dk n=10 ROI +%43; 5 dk n=11 ROI +%2. Hiçbir grupta 30 kayıt yok → KURAL DEĞİŞİKLİĞİ YOK. 29 Kasım kararları ≥30 kayıt birikince değerlendirilecek.
- VERİ KAYNAĞI EKLENDİ — Kalshi (ABD düzenlemeli tahmin borsası; anahtarsız, ücretsiz). 6 ligin hepsinde (Süper Lig dahil; 1. Lig yok) maç sonucu ve alt/üst pazarları var; Beşiktaş–Galatasaray'da GS tarafında 1,4 milyon kontrat hacim. Bitmiş maçın saatlik fiyat geçmişi ücretsiz. Karneye yeni alanlar: kal_p (kilit anında seçilen tarafın Kalshi olasılığı), kal_move (kilitten önceki 24 saatte o tarafa olasılık değişimi), kal_vol (24 saat hacmi). Kurallara girmez; ölçülür.
  - Geriye dönük deneme (karnedeki 98 MS/AÜ kaydı, %100 eşleşti): Kalshi olasılığı Pinnacle'a çok yakın (ortalama mutlak fark 3 puan; Kalshi ort. %40, Pinnacle %43, iddaa %48) → Kalshi ≈ adil fiyat; iddaa marjı yüzünden "Kalshi'ye göre değer" hiçbir kayıtta pozitif değil (bu yüzden kural olarak kullanılamaz).
  - Hareket: kal_move ≥ +2 puan n=75 tutma %53 ROI +%5; < +2 puan n=11 tutma %27 ROI −%35; ≥ +4 puan n=34 tutma %68 ROI +%14. DİKKAT: aynı veriye bakılarak seçildi, kilit kopyaları tekrar sayılıyor, çoğu eski kurallar dönemi. Hipotez: "Kalshi 24 saatte aynı yöne ≥4 puan oynadıysa sinyal daha iyi". Doğrulama ölçütü: 1 Aralık sonrası ≥30 yeni gösterilen kayıtta ≥+4p grubunun ROI'si diğerlerinden yüksek kalırsa önce gölge etiket, sonra kural.
- Bilinen sınır — Kalshi Süper Lig alt/üst pazarları maça <24 saat kala açılıyor; bu maçlarda kal_move boş kalır (kal_p dolu).

## 2026-12-08 (haftalık çalışma #2)
- Sağlık — döngü 1–8 Aralık arası günde ~52 veri commit'i (kesinti yok); status temiz (tüm kaynaklar ok, Asya kotası 28/230); Vercel son commit'i yayınlıyor; pending'de tek TR2 maçı sonuç bekliyor (normal). Karnedeki 3 "bilinmiyor" eski İY kaydı (pazar kaldırıldı), zararsız.
- Durum — 29 Kasım sonrası gösterilen lock=60: n=12, tuttu 5 (%42; beklenen %55), ROI −%21, CLV ort. +%3,7, 10/12 pozitif. Bu hafta (1 Aralık+): n=8, 3 tuttu, ROI −%33, CLV 7/8 pozitif. Kapanışı yeniyoruz ama sonuç kötü → n küçük, şans payı büyük. %80 hedefi: uzak (n<40).
- Kilitler (yeni dönem, gölge dahil): 60 dk n=51 ROI +%8; 45 dk n=47 ROI −%1; 5 dk n=56 ROI −%18. 60 dk kilidi en iyi; değişiklik yok.
- Gizli 2.80+ (yeni dönem, lock60) n=24 tutma %33 (beklenen %27) ROI +%33 — eski dönemin (−%82) tersi. n<30 → gizli kalır; ≥30 olunca yeniden bakılacak.
- KURAL DEĞİŞİKLİĞİ YOK (hiçbir alt grupta ≥30 kayıt yok).
- Önceki hipotez kontrolü — Kalshi ≥+4 puan hareket (1 Aralık hipotezi): yeni dönemde <2.80 lock60 n=13 ROI −%22, diğerleri n=11 ROI +%17 → şimdilik TUTMUYOR; kurala alınmadı, ölçüm sürüyor.
- Yeni hipotez (geriye dönük deneme) — "geç düşüş" (düşüşün ≥%60'ı son ölçümlerde, alan: late): tüm geçmiş <2.80 lock60 late n=57 tutma %47 (bekl. %53) ROI −%8; erken n=24 tutma %67 ROI +%27. Bağımsız dönemlerde aynı yön (yeni dönem: late n=14 ROI −%50, erken n=13 +%24). Erken grup <30 → kural yok. Ölçüt: erken grup ≥30 olduğunda fark ≥15 puan ROI sürerse geç sinyaller gölgeye alınır.
- Denenen yöntem — iddaa/Pinnacle oran oranı (değer): pin_odd dolu yalnız 50 kayıt; <0,90 n=39 ROI +%17, 0,90–0,95 n=11 −%17; iddaa hiç Pinnacle'ın üstünde değil. Kayıt az, sonuç yok; ölçüm sürüyor.
- Denenemeyen kaynak — Smarkets borsası (anahtarsız hacim/fiyat API'si): kabuktan 403; geçici workflow ile canlı deneme bu oturumda izin almadı. Sonraki hafta tekrar denenecek (borsa hacmi = keskin para göstergesi adayı).

## 2026-12-15 (haftalık çalışma #3)
- Sağlık — döngü günde 52–53 veri commit'i, 50 dk'dan uzun kesinti yok; status temiz; Asya kotası 55/230; Vercel son commit'i yayınladı (commit durumu: success); pending boş. Hafta arası tek maç takipte (normal).
- Durum — 29 Kasım sonrası gösterilen lock=60: n=20, tuttu 8 (%40; beklenen %55), ROI −%29, CLV ort. +%3,2, 17/20 pozitif. Bu hafta: n=8, 3 tuttu, ROI −%40, CLV 7/8 pozitif. Durma şartı (n≥40 ve ≥%80) yok.
- Kilitler (yeni dönem, gölge dahil): 60 dk n=80 ROI +%19; 45 dk n=77 +%15; 5 dk n=87 −%20. <2.80'de üçü de ekside (−%22/−%10/−%17). Değişiklik yok.
- DENENEN YÖNTEM: iddaa'da değer var mı — git geçmişinden 7 Kasım–14 Aralık oran serileri çıkarıldı, Pinnacle payı ayıklanıp iddaa oranıyla çarpıldı. Maça 48/24/12/6/3/1 saat kala iddaa'nın beklenen getirisi ort. −%14 (<2.80, her saatte n≈1200–1500) ve HİÇBİR oran adil fiyatın üstünde değil. Gerçek skorlarla (ESPN, 298 maç, 1 saat kala n=1298) ROI −%14 [%95 aralık −17,−12] = beklenenle aynı. Sinyallerin ilk görüldüğü an bile −%13/−%15. SONUÇ: CLV'nin +%3 olması iddaa'nın ~%14 payını kapatmıyor; "iddaa > Pinnacle adil" değer kuralı iddaa'da sinyal üretmez, tekrar deneme.
- %80 HEDEFİ — sitede izin verilen oranlarda (≥1.25) Pinnacle'a göre en yüksek adil olasılık ~%70 (1298 kayıtta ≥%75 hiç yok). %80 kalıcı tutma bu oran aralığında beklenemez; alt oranlara inmek tutmayı artırır ama payı (−%12) kapatmaz. Hedefi tutturmak için oran düşürülmedi.
- KURAL DEĞİŞİKLİĞİ (1) — HIDE_LATE: geç hareketler (late) gölgeye alındı. Gerekçe: 8 Aralık'ta önceden yazılan ölçüt doldu: tüm geçmiş <2.80 (kilit alanı olmayan kasım kayıtları + lock60) erken n=30 tutma %67 ROI +%24, geç n=65 tutma %45 ROI −%14 (fark 38 puan ≥15). Üç dönemde aynı yön; ölçüt yazıldıktan sonraki hafta: erken n=6 +%12, geç n=9 −%65.
  - KARŞI KANIT (saklanmıyor): bağımsız geniş örnekte (Pinnacle düşüşü %4–8) yön TERS: erken n=27 −%34, geç n=82 −%12; ≥%2 düşüşlerin hepsinde ikisi de −%22. Kapanış fiyatına göre de fark yok (−%15,0 / −%15,5). Etki büyük olasılıkla kısmen şans; kesin faydası yalnız daha az bahis. Güçlü+ alt grubunda erken n=16 (<30).
  - Geri alma ölçütü: 15 Aralık sonrası güçlü+ <2.80 kayıtlarda iki grup da ≥30 olunca erken ROI − geç ROI <10 puan ise HIDE_LATE=False.
- 2.80+ — yeni dönem n=38 (≥30, söz verilen bakış): tutma %42, ROI +%63; ama eski dönem n=19 −%82, toplam n=57 +%15, aynı dönemin 5 dk kilidi n=33 −%24. Dönemler ve kilitler çelişiyor → gizli kalır. Ölçüt: 15 Aralık sonrası ≥30 yeni lock60 kayıtta ROI >0 ve 5 dk kilidi de ≥0 ise yeniden değerlendir.
- Önceki hipotez — Kalshi ≥+4 puan: yeni dönem <2.80 n=16 ROI −%26, diğerleri n=19 −%24 → fark yok, tutmuyor; ölçüm sürüyor, kural adayı değil. Asya onayı <2.80: onaylı n=4, onaysız n=7 → yetersiz.
- Limit artışı — 80 kaydın ölçülen 76'sında limit zaten artmış; ayırt edici değil, kural adayı olamaz. Handikap da ölçülen 27 kaydın hepsinde aynı yönde; aynı sebeple elendi.
- VERİ ALANI EKLENDİ — fair_p (kilit anında Pinnacle'ın payı ayıklanmış olasılığı); odd×fair_p−1 = beklenen getiri. Kurallara girmez.
- HATA DÜZELTME — gölgeye düşen (2.80'i geçen, zayıflayan, geç harekete dönen) sinyal siteden sessizce kayboluyordu; artık nedeniyle "kalktı" notu çıkıyor. Hiç gösterilmemiş gölge sinyaller için not çıkmıyor.
- Smarkets hacmi bu hafta denenmedi: yukarıdaki sonuç gereği asıl engel bilgi eksikliği değil iddaa payı; önceliği düştü.
