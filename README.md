# Yargıtay Karar Arama MCP (güncel arayüz)

Yargıtay'ın güncellenmiş karar arama sitesi olan [karararama.yargitay.gov.tr](https://karararama.yargitay.gov.tr) üzerinde arama yapan ve karar tam metnini getiren bir MCP sunucusudur. Claude Desktop gibi MCP destekli istemcilere eklenir, sonra sohbetten doğal Türkçe ile "Yargıtay'da haksız fesih kararlarını ara" demek yeter.

Sitenin eski arayüzü kaldırıldığı için eski API'yi kullanan araçlar çalışmıyor. Bu sunucu sitenin yeni arayüzünün kullandığı yapıya göre yazıldı.

## Araçlar

| Araç | İşlev |
|---|---|
| `yargitay_karar_ara` | Kelime veya ifade, daire, esas ve karar yılı, karar tarihi aralığına göre arama. Sayfalama destekler. |
| `yargitay_karar_metni` | Arama sonucundaki `id` ile kararın tam metnini düz metin olarak getirir. |
| `yargitay_daire_listesi` | Geçerli daire ve kurul adlarını listeler. |

Kesin ifade aramak için çift tırnak kullanın: `"haksız fesih"`. Arama metni en az 3 karakter olmalıdır. Tarihler `GG.AA.YYYY` biçimindedir.

## Kolay kurulum (Windows, önerilen)

1. Bu sayfada yeşil **Code** düğmesi, sonra **Download ZIP**.
2. İndirilen zip'e sağ tıklayıp **Tümünü ayıkla** deyin.
3. Çıkan klasörde **`kur.bat`** dosyasına çift tıklayın. Python yoksa kendisi kurar. "KURULUM TAMAM" yazısını görene kadar bekleyin.
4. Claude Desktop'u tamamen kapatıp yeniden açın (sağ alttaki simgeden de çıkış yapın).
5. Yeni bir sohbette şunu yazın: `Yargıtay'da "haksız fesih" kararlarını ara`

Windows "bilinmeyen yayıncı" uyarısı verirse **Daha fazla bilgi → Yine de çalıştır** deyin.

## Elle kurulum

Python 3.10 veya üzeri gerekir.

```bash
git clone https://github.com/ekinaksoy-hub/yargitaykarararamaguncel.git
cd yargitaykarararamaguncel
pip install -r requirements.txt
```

Claude Desktop yapılandırma dosyasına (`claude_desktop_config.json`) şunu ekleyin. Yolları kendi bilgisayarınıza göre değiştirin:

```json
{
  "mcpServers": {
    "yargitay": {
      "command": "python",
      "args": ["C:\\yol\\yargitaykarararamaguncel\\server.py"],
      "env": { "MCP_TRANSPORT": "stdio" }
    }
  }
}
```

Claude Desktop'u tamamen kapatıp yeniden açın.

## Uzak sunucu olarak çalıştırma (isteğe bağlı)

```bash
docker build -t yargitay-mcp .
docker run -p 8000:8000 -e MCP_PATH=/mcp-<uzun-rastgele-deger> yargitay-mcp
```

Kimlik doğrulaması yoktur. Adresi bilen herkes kullanabilir. Bu nedenle `MCP_PATH` değerini tahmin edilemez seçin ve kimseyle paylaşmayın.

## Notlar

- Sitenin resmî, belgelenmiş bir API'si yoktur. Site arayüzü değişirse sunucunun güncellenmesi gerekebilir.
- İstekler arasında en az 2 saniye beklenir (`YARGITAY_MIN_INTERVAL` ile değişir). Siteye aşırı yük bindirmeyin.
- Karar metinleri kişisel veri içerebilir. KVKK ve sitenin kullanım koşullarına uyum kullanıcının sorumluluğundadır.
- Bu proje Yargıtay Başkanlığı ile bağlantılı değildir, resmî bir araç değildir. Kararlar dilekçeye konmadan önce kaynağından doğrulanmalıdır.
