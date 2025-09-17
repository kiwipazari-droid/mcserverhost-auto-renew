# MCServerHost Auto-Renew Service

Bu servis MCServerHost sunucunuzu otomatik olarak her saat başı renew eder.

## Kurulum

1. Bu repository'yi fork edin
2. Render.com'da yeni web service oluşturun
3. Bu repository'yi bağlayın
4. Environment variables ayarlayın:
   - `SERVER_ID`: MCServerHost server ID'niz (46465985)
   - `USERNAME`: MCServerHost email adresiniz
   - `PASSWORD`: MCServerHost şifreniz

## Endpoints

- `/` - Ana sayfa ve durum kontrolü
- `/health` - JSON health check
- `/manual-renew` - Manuel renew tetikle
- `/logs` - Son log kayıtları

## Özellikler

- ✅ Saat başı otomatik renew
- ✅ Otomatik login
- ✅ Error handling
- ✅ Web interface
- ✅ Health monitoring

## Not

Render.com free plan ayda 750 saat limit vardır. Bu servis için yeterlidir.