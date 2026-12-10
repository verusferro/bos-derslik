# boş derslik

Boğaziçi Üniversitesi'nde hangi dersliklerin hangi saatte boş olduğunu gösteren tek sayfalık site.

- **Saate göre:** gün, kampüs ve saat aralığı seç, o aralıkta boş olan derslikleri gör.
- **Dersliğe göre:** bina ve derslik seç, haftalık boş/dolu tablosunu gör; tabloyu görsel olarak kopyala ya da indir.
- **Hocaya göre:** hocanın adını yaz ya da bölümünden seç, hangi gün hangi saatte hangi derslikte dersi olduğunu gör.

Veri, [registration.boun.edu.tr](https://registration.boun.edu.tr/scripts/schdepsel.asp) ders programından alınır. Bir derslik yalnızca programda o saat için yazılıysa dolu sayılır.

## Derleme

```sh
python3 build.py           # data.json'dan index.html üretir
python3 build.py --fetch   # ders programını yeniden indirir (~20 sn)
```

`index.html` tek başına çalışır; olduğu gibi herhangi bir statik barındırmaya yüklenebilir.
