# boş derslik

Boğaziçi Üniversitesi'nde hangi dersliklerin hangi saatte boş olduğunu gösteren tek sayfalık site.

- **Saate göre:** gün, kampüs ve saat aralığı seç, o aralıkta boş olan derslikleri gör.
- **Dersliğe göre:** bina ve derslik seç, haftalık boş/dolu tablosunu gör; tabloyu görsel olarak kopyala ya da indir.
- **Hocaya göre:** hocanın adını yaz ya da bölümünden seç; ders programını ve varsa ofisini gör.

Veri, [registration.boun.edu.tr](https://registration.boun.edu.tr/scripts/schdepsel.asp) ders programından alınır. Bir derslik yalnızca programda o saat için yazılıysa dolu sayılır.

## Derleme

```sh
python3 build.py                    # önbellekteki data.json'dan index.html üretir
python3 build.py --fetch-schedule   # ders programını yeniden indirir (~20 sn)
python3 build.py --fetch-offices    # herkese açık ofis bilgilerini offices.json'a indirir (~22 dk)
python3 build.py --fetch-schedule --fetch-offices  # ikisini de yeniler
```

`--fetch`, `--fetch-schedule` ile aynıdır. Parametresiz derleme ağ isteği yapmaz. `offices.json` (herkese açık personel profilleri) ile `burehber_offices.json` (eşleştirilmiş oda numaraları) birleştirilir. İki kaynak farklıysa BURehber’deki oda kullanılır. `--fetch-offices` yalnızca açık profilleri yeniler; derleme BURehber’e bağlanmaz.

`index.html` tek başına çalışır; olduğu gibi herhangi bir statik barındırmaya yüklenebilir.
