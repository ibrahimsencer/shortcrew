# shortcrew

**Zevkinizi öğrenen, kısa videolar için bir film ekibi.** Ücretsiz, yerel, MIT.

"Ahtapotun neden üç kalbi olduğunu anlatan bir video yap" dersiniz. Yönetmen, yazarlar, senaryo doktoru, uyum
denetimi, ses yönetmeni, besteci, sanat yönetmeni, kurgucu ve eleştirmen sırayla işini yapar, birbirine yazılı
devir bırakır ve iki kez durup size sorar. Video siz görmeden ölçülür. Sizin kararınız, sizin sözlerinizle bir zevk
defterine yazılır; ekip bir sonraki videoda onu okur.

## Farkı
- **Ölçülmüş kalite kapısı:** ses yüksekliği, gerçek tepe, kırpılma, müzik tizi, ölü sessizlik, ilk 1,5 saniyede kanca,
  donuk görüntü, konuşma hızı, senaryo ile gerçekten duyulanın karşılaştırması. Her eşik gerçek bir yaratıcı kararından geldi.
- **Sizin zevkinize göre eleştirmen:** genel bir modelin beğenisine değil, sizin geçmiş kararlarınıza göre puanlar.
- **Öğrenme:** zevk defteri → kurallar → eşikler; beğendikleriniz ile beğenmediklerinizi ayıran rapor.
- **Maliyet sıfır:** yerel ses (Kokoro), yerel görsel (Z-Image-Turbo), yerel müzik kütüphanesi, başsız Chrome ile render.
- **Bestelenmiş müzik:** `cinescore/` videonun tam süresine göre gerçek bir partisyon yazar ve gerçek orkestra
  kayıtlarıyla (VSCO 2 CE) çalar. Sahnenin duygusuna göre iki üslup arasında seçer: sakin anlarda sade ve boşluklu,
  gerilim ve dorukta dizi müziği dili. Senaryoda `"music": "cinescore:nostalgia"` yazmak yeter.
- **Marka kiti:** logo dosyası, renkler, yazı tipleri, ses, müzik eşlemesi, kırmızı çizgiler.

## Hızlı başlangıç
```bash
scripts/setup.sh
python -m shortcrew new curio ilk-video
python -m shortcrew make projects/curio/ilk-video/script.json
python -m shortcrew verdict projects/curio/ilk-video liked "kanca iyi, müzik fazla tatlı"
```
Ayrıntılar İngilizce README'de. Lisans: MIT.
