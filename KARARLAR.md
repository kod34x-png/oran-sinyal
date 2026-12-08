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
