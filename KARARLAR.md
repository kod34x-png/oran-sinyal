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
