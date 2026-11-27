# Yargıtay Karar Arama MCP

karararama.yargitay.gov.tr için MCP sunucusu. Araçlar: yargitay_karar_ara, yargitay_karar_metni, yargitay_daire_listesi.

Docker: `docker build -t yargitay-mcp .` ; ortam değişkeni MCP_PATH=/mcp-<uzun-rastgele> ; adres: https://<host><MCP_PATH>
Yerel: `MCP_TRANSPORT=stdio python server.py`
